"""霜结的誓金枝：精炼参数、战技/月结晶命中触发、月笼队友增益、到期边界及多人隔离。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import ActionRequest, PartyMember, apply_action_result, calculate_action, load_character, load_weapon
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.weapons.golden_frostbound_oath.mechanics import expire_golden_frostbound_oath
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.yelan import actions as yelan

SOURCE = 'weapon:goldenfrostboundoath'
YELAN_ID = 10000060
ZIBAI_ID = 10000126


def make_request(refinement=1, *, action=None, moondrift=False, active_index=0):
    party = [
        PartyMember(
            character=load_character('yelan'),
            weapon=load_weapon('goldenfrostboundoath', refinement=refinement),
        ),
        PartyMember(character=load_character('zibai')),
    ]
    return ActionRequest(
        action=action or yelan.cast_skill(),
        party=party,
        active_index=active_index,
        moondrift=moondrift,
    )


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15516
    assert registration.metadata.name == '霜结的誓金枝'
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinements_self_and_team_buffs(refinement):
    def_pct = (12 + 4 * refinement) / 100
    self_bonus = (30 + 10 * refinement) / 100
    team_bonus = (15 + 5 * refinement) / 100

    # 未触发时只有常驻防御力
    r0 = make_request(refinement, moondrift=True)
    buffs0 = resolve_member_snapshot(r0, 0).buffs
    assert sum(b.defense_percent for b in buffs0 if b.name == '霜结的誓金枝') == pytest.approx(def_pct)
    assert sum(b.elemental_damage_bonus.get(Element.GEO, 0) for b in buffs0) == 0.0

    # 普攻不触发
    r_na = apply_action_result(
        make_request(refinement, action=yelan.cast_normal_attack(1), moondrift=True),
        calculate_action(make_request(refinement, action=yelan.cast_normal_attack(1), moondrift=True)),
    )
    assert YELAN_ID not in r_na.equipment_states

    # 战技命中（触发本次不吃，命中后激活自身与月笼队友增益）
    res_skill = calculate_action(r0)
    assert not any('霜妖精' in u.name for u in res_skill.damages[0].buff_usages)
    r1 = apply_action_result(r0, res_skill)
    assert r1.equipment_states[YELAN_ID].effect(SOURCE).self_active is True
    assert r1.equipment_states[YELAN_ID].effect(SOURCE).team_active is True

    # 自身吃 40%~80% 岩伤与月结晶增伤，不吃队友那份
    buffs_self = resolve_member_snapshot(r1, 0).buffs
    assert sum(b.elemental_damage_bonus.get(Element.GEO, 0) for b in buffs_self) == pytest.approx(self_bonus)
    lc_self = [
        m.damage_bonus
        for b in buffs_self
        for m in b.reaction_modifiers
        if Reaction.LUNAR_CRYSTALLIZE in m.reactions
    ]
    assert sum(lc_self) == pytest.approx(self_bonus)

    # 队友（兹白）吃 20%~40% 岩伤与月结晶增伤
    buffs_team = resolve_member_snapshot(r1, 1).buffs
    assert sum(b.elemental_damage_bonus.get(Element.GEO, 0) for b in buffs_team) == pytest.approx(team_bonus)
    lc_team = [
        m.damage_bonus
        for b in buffs_team
        for m in b.reaction_modifiers
        if Reaction.LUNAR_CRYSTALLIZE in m.reactions
    ]
    assert sum(lc_team) == pytest.approx(team_bonus)

    # 到期清除
    r_team_exp = expire_golden_frostbound_oath(r1, YELAN_ID, 'team')
    assert sum(b.elemental_damage_bonus.get(Element.GEO, 0) for b in resolve_member_snapshot(r_team_exp, 1).buffs) == 0.0
    assert sum(b.elemental_damage_bonus.get(Element.GEO, 0) for b in resolve_member_snapshot(r_team_exp, 0).buffs) == pytest.approx(self_bonus)

    r_self_exp = expire_golden_frostbound_oath(r_team_exp, YELAN_ID, 'self')
    assert sum(b.elemental_damage_bonus.get(Element.GEO, 0) for b in resolve_member_snapshot(r_self_exp, 0).buffs) == 0.0


def test_no_moondrift_off_field_miss_and_isolation():
    # 无月笼时只激活自身效果，不激活队友效果
    r_no_drift = make_request(1, moondrift=False)
    r_after = apply_action_result(r_no_drift, calculate_action(r_no_drift))
    assert r_after.equipment_states[YELAN_ID].effect(SOURCE).self_active is True
    assert r_after.equipment_states[YELAN_ID].effect(SOURCE).team_active is False

    # 后台战技命中也可触发
    r_off = make_request(1, moondrift=True, active_index=1)
    r_off_after = apply_action_result(r_off, calculate_action(r_off))
    assert r_off_after.equipment_states[YELAN_ID].effect(SOURCE).self_active is True

    # 未命中不触发
    r_miss = make_request(1, moondrift=True).model_copy(update={'hit': False})
    r_miss_after = apply_action_result(r_miss, calculate_action(r_miss))
    assert YELAN_ID not in r_miss_after.equipment_states

    # 多人同武器状态隔离
    party = [
        PartyMember(character=load_character('yelan'), weapon=load_weapon('goldenfrostboundoath', refinement=1)),
        PartyMember(character=load_character('fischl'), weapon=load_weapon('goldenfrostboundoath', refinement=2)),
    ]
    r_multi = ActionRequest(action=yelan.cast_skill(), party=party, moondrift=True)
    r_multi_after = apply_action_result(r_multi, calculate_action(r_multi))
    assert r_multi_after.equipment_states[YELAN_ID].effect(SOURCE).self_active is True
    assert 10000031 not in r_multi_after.equipment_states
