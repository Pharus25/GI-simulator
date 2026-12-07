"""白雨心弦：精炼参数、三种独立叠层、掉层后 4 秒爆发暴击保留及多人隔离。"""
import pytest

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.engine.health import apply_health_changes, initialize_health
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.weapons.silvershower_heartstrings.mechanics import expire_silvershower_heartstrings
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.health import HealthChange
from gi_simulator.skills.sigewinne import actions as sigewinne
from gi_simulator.skills.yelan import actions as yelan

SOURCE = 'weapon:silvershowerheartstrings'


def make_request(refinement=1, *, holder='yelan', action=None, active_index=0):
    party = [
        PartyMember(
            character=load_character(holder),
            weapon=load_weapon('silvershowerheartstrings', refinement=refinement),
        ),
        PartyMember(character=load_character('furina')),
    ]
    default_action = sigewinne.cast_skill() if holder == 'sigewinne' else yelan.cast_skill()
    req = ActionRequest(action=action or default_action, party=party, active_index=active_index)
    return initialize_health(req)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15513
    assert registration.metadata.name == '白雨心弦'
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_three_stacks_and_linger_refinements(refinement):
    hp1 = (9 + 3 * refinement) / 100
    hp2 = 2 * hp1
    hp3 = (30 + 10 * refinement) / 100
    burst_cr = (21 + 7 * refinement) / 100
    yelan_id = 10000060

    # 1. 生命之契增加 -> 1 层
    r_base = make_request(refinement, holder='yelan')
    r_bond, _, _ = apply_health_changes(
        r_base, [HealthChange(source_id=yelan_id, target_id=yelan_id, reason='bond', amount=1000)]
    )
    assert r_bond.equipment_states[yelan_id].effect(SOURCE).stacks == 1
    buffs_1 = resolve_member_snapshot(r_bond, 0, damage_type='burst').buffs
    assert sum(b.hp_percent for b in buffs_1 if '疗护' in b.name) == pytest.approx(hp1)
    assert sum(b.crit_rate for b in buffs_1 if '爆发暴击' in b.name) == 0.0

    # 生命之契减少不叠层
    r_bond_dec, _, _ = apply_health_changes(
        r_bond, [HealthChange(source_id=yelan_id, target_id=yelan_id, reason='bond', amount=-500)]
    )
    assert r_bond_dec.equipment_states[yelan_id].effect(SOURCE).stacks == 1

    # 2. 在场施放战技 -> 2 层
    r_two = apply_action_result(r_bond, calculate_action(r_bond))
    assert r_two.equipment_states[yelan_id].effect(SOURCE).stacks == 2
    buffs_2 = resolve_member_snapshot(r_two, 0, damage_type='burst').buffs
    assert sum(b.hp_percent for b in buffs_2 if '疗护' in b.name) == pytest.approx(hp2)
    assert sum(b.crit_rate for b in buffs_2 if '爆发暴击' in b.name) == 0.0

    # 3. 补上治疗层 -> 3 层，获得满层生命与爆发暴击
    state_two = r_two.equipment_states[yelan_id].effect(SOURCE).model_copy(update={'healing_stack': True})
    r_three = r_two.model_copy(deep=True)
    r_three.equipment_states[yelan_id].effects[SOURCE] = state_two
    assert r_three.equipment_states[yelan_id].effect(SOURCE).stacks == 3
    buffs_3 = resolve_member_snapshot(r_three, 0, damage_type='burst').buffs
    assert sum(b.hp_percent for b in buffs_3 if '疗护' in b.name) == pytest.approx(hp3)
    assert sum(b.crit_rate for b in buffs_3 if '爆发暴击' in b.name) == pytest.approx(burst_cr)

    # 非爆发不吃爆发暴击
    buffs_skill = resolve_member_snapshot(r_three, 0, damage_type='skill').buffs
    assert sum(b.crit_rate for b in buffs_skill if '爆发暴击' in b.name) == 0.0

    # 4. 掉一层（例如治疗层到期）-> 变 2 层生命，爆发暴击保留 4 秒
    r_drop = expire_silvershower_heartstrings(r_three, yelan_id, 'healing')
    assert r_drop.equipment_states[yelan_id].effect(SOURCE).stacks == 2
    assert r_drop.equipment_states[yelan_id].effect(SOURCE).burst_cr_linger is True
    buffs_drop = resolve_member_snapshot(r_drop, 0, damage_type='burst').buffs
    assert sum(b.hp_percent for b in buffs_drop if '疗护' in b.name) == pytest.approx(hp2)
    assert sum(b.crit_rate for b in buffs_drop if '爆发暴击' in b.name) == pytest.approx(burst_cr)

    # 5. 4 秒保留结束 -> 爆发暴击移除
    r_linger_end = expire_silvershower_heartstrings(r_drop, yelan_id, 'linger')
    buffs_end = resolve_member_snapshot(r_linger_end, 0, damage_type='burst').buffs
    assert sum(b.crit_rate for b in buffs_end if '爆发暴击' in b.name) == 0.0


def test_sigewinne_healing_off_field_and_multiple_holders_isolation():
    # 希格雯施放战技同时获得战技层与治疗层（2 层）
    r_sige = make_request(1, holder='sigewinne', action=sigewinne.cast_skill())
    r_sige_after = apply_action_result(r_sige, calculate_action(r_sige))
    sige_state = r_sige_after.equipment_states[10000095].effect(SOURCE)
    assert sige_state.skill_stack is True
    assert sige_state.healing_stack is True
    assert sige_state.stacks == 2

    # 后台战技不叠层，但后台生命之契增加可叠层
    r_off = make_request(1, holder='yelan', active_index=1)
    r_off_skill = apply_action_result(r_off, calculate_action(r_off))
    assert 10000060 not in r_off_skill.equipment_states

    r_off_bond, _, _ = apply_health_changes(
        r_off, [HealthChange(source_id=10000060, target_id=10000060, reason='bond', amount=1000)]
    )
    assert r_off_bond.equipment_states[10000060].effect(SOURCE).bond_stack is True

    # 多人同武器状态隔离
    party = [
        PartyMember(character=load_character('sigewinne'), weapon=load_weapon('silvershowerheartstrings', refinement=1)),
        PartyMember(character=load_character('yelan'), weapon=load_weapon('silvershowerheartstrings', refinement=2)),
    ]
    r_multi = initialize_health(ActionRequest(action=sigewinne.cast_skill(), party=party))
    r_multi_after = apply_action_result(r_multi, calculate_action(r_multi))
    assert r_multi_after.equipment_states[10000095].effect(SOURCE).stacks == 2
    assert 10000060 not in r_multi_after.equipment_states
