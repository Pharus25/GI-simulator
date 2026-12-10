"""苇海信标：精炼参数、战技命中与受伤触发 8 秒攻击力（前后台均可）、无护盾时生命值上限提升。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.beacon_of_the_reed_sea.mechanics import expire_beacon
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.health import HealthChange, HealthState
from gi_simulator.skills.dehya import actions as dehya

DEHYA = 10000079
SOURCE = 'weapon:beaconofthereedsea'


def request(refinement=1, *, shielded=False, active=0):
    r = ActionRequest(action=dehya.cast_skill(), shielded=shielded, active_index=active, party=[
        PartyMember(character=load_character('dehya'), weapon=load_weapon('beaconofthereedsea', refinement=refinement)),
        PartyMember(character=load_character('zhongli')),
    ])
    for i, m in enumerate(r.party):
        hp = resolve_member_stats(r, i)['hp']
        r.health_states[m.character.id] = HealthState(current=hp, maximum=hp)
    return r


def state(r):
    return r.equipment_states.get(DEHYA, EquipmentState()).effect(SOURCE)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 12511
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_unshielded_hp_and_dual_attack_buffs(refinement):
    atk = (15 + 5 * refinement) / 100
    hp_pct = (24 + 8 * refinement) / 100

    # 无护盾时提高生命值上限；在场有护盾时不提高；后台即使有护盾也提高（护盾只保护场上角色）。
    r = request(refinement, shielded=False, active=0)
    assert any(b.name == '苇海信标·沙海守望' and b.hp_percent == pytest.approx(hp_pct)
               for b in resolve_member_snapshot(r, 0).buffs)
    assert not any(b.name == '苇海信标·沙海守望'
                   for b in resolve_member_snapshot(request(refinement, shielded=True, active=0), 0).buffs)
    assert any(b.name == '苇海信标·沙海守望' and b.hp_percent == pytest.approx(hp_pct)
               for b in resolve_member_snapshot(request(refinement, shielded=True, active=1), 0).buffs)

    # 战技命中（含后台）触发 8 秒攻击力提升。
    r_skill = apply_action_result(request(refinement, active=1), calculate_action(request(refinement, active=1)))
    assert state(r_skill).skill_active
    assert any(b.name == '苇海信标·战技' and b.attack_percent == pytest.approx(atk)
               for b in resolve_member_snapshot(r_skill, 0).buffs)

    # 受伤触发 8 秒攻击力提升，两者可叠加。
    effects = ActionEffects()
    settle_health(r_skill, [HealthChange(source_id=DEHYA, target_id=DEHYA, amount=-100, reason='damage')], effects)
    assert state(r_skill).damaged_active
    assert any(b.name == '苇海信标·受击' and b.attack_percent == pytest.approx(atk)
               for b in resolve_member_snapshot(r_skill, 0).buffs)

    r_exp = expire_beacon(expire_beacon(r_skill, 'dehya', 'skill'), 'dehya', 'damaged')
    assert not state(r_exp).skill_active and not state(r_exp).damaged_active


def test_battle_skill_damage_and_shield_hp():
    party = [PartyMember(character=load_character('dehya'), weapon=load_weapon('beaconofthereedsea')),
             PartyMember(character=load_character('zhongli'))]
    steps = [ActionCommand(action='skill'), ActionCommand(action='normal', incoming_damage=500), Wait(frames=500)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    skill_exp = [e for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'beaconofthereedsea.skill']
    dmg_exp = [e for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'beaconofthereedsea.damaged']
    assert len(skill_exp) == 1 and len(dmg_exp) == 1

    # 开盾后迪希雅在场不应有生命值加成。
    shielded_steps = [Swap(actor='zhongli'), ActionCommand(action='skill_hold'), Swap(actor='dehya'),
                      ActionCommand(action='normal'), Wait(frames=30)]
    out_s = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=shielded_steps)], log_mode='full'))
    assert out_s.completed, out_s.error
    dehya_hits = [e for e in out_s.logs if e.kind == 'damage' and e.actor == DEHYA]
    assert dehya_hits and not any(u['name'] == '苇海信标·沙海守望' for u in dehya_hits[0].details['buff_usages'])
