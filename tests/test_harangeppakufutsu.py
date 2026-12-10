"""波乱月白经津：精炼参数、队友施放战技积累波穗（装备者不在场，0.3 秒一次，至多两层）、装备者施放战技转为波乱与到期。

同时验收通用的 ``EquipmentEffect.on_party_cast``：施法者以外的队员装备也会收到施放通知。
"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.haran_geppaku_futsu.mechanics import expire_haran
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing
from gi_simulator.skills.zhongli import actions as zhongli

KEQING = 10000042
SOURCE = 'weapon:harangeppakufutsu'


def request(refinement=1):
    return ActionRequest(action=keqing.cast_normal_attack(1), party=[
        PartyMember(character=load_character('keqing'), weapon=load_weapon('harangeppakufutsu', refinement=refinement)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, caster=0, active=None):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster,
                                        'active_index': caster if active is None else active})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE)


def normal_bonus(r):
    buffs = resolve_member_snapshot(r, 0, damage_type='normal').buffs
    return sum(b.damage_bonus for b in buffs if b.name.startswith('波乱月白经津·波乱'))


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 11510
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_wavespike_and_ripping(refinement):
    elemental, per = (9 + 3 * refinement) / 100, (15 + 5 * refinement) / 100
    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.all_elemental_damage_bonus for b in buffs if b.name == '波乱月白经津') == pytest.approx(elemental)
    r, _ = step(r, zhongli.cast_skill(), caster=1)
    assert state(r).wavespike == 1 and not state(r).ready
    # 间隔中不再积累。
    r, _ = step(r, zhongli.cast_skill(), caster=1)
    assert state(r).wavespike == 1
    for _ in range(2):
        r, _ = step(expire_haran(r, 'keqing', 'icd'), zhongli.cast_skill(), caster=1)
    assert state(r).wavespike == 2
    r, cast = step(r, keqing.cast_skill())
    assert state(r).wavespike == 0 and state(r).ripping == 2
    assert normal_bonus(r) == pytest.approx(2 * per)
    # 波乱只提高普通攻击伤害：本次战技伤害不受益。
    assert not any(u.name.startswith('波乱月白经津·波乱') for d in cast.damages for u in d.buff_usages)
    r = expire_haran(r, 'keqing', 'ripping')
    assert state(r).ripping == 0 and normal_bonus(r) == 0


def test_non_triggers():
    r = request()
    # 自己施放但没有波穗：什么都不发生；普攻、爆发不积累。
    r, _ = step(r, keqing.cast_skill())
    assert state(r).ripping == 0 and state(r).wavespike == 0
    r, _ = step(r, zhongli.cast_normal(1), caster=1)
    r, _ = step(r, zhongli.cast_burst(), caster=1)
    assert state(r).wavespike == 0
    # 一层波穗后，装备者在场施放元素爆发不会消耗波穗。
    r, _ = step(r, zhongli.cast_skill(), caster=1)
    r, _ = step(r, keqing.cast_burst())
    assert state(r).wavespike == 1 and state(r).ripping == 0
    r, _ = step(r, keqing.cast_skill())
    assert state(r).ripping == 1


def test_battle_ripping_window():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('keqing'), weapon=load_weapon('harangeppakufutsu')),
               PartyMember(character=load_character('zhongli'))],
        rotations=[Rotation(steps=[Swap(actor='zhongli'), ActionCommand(action='skill'), Swap(actor='keqing'),
                                   ActionCommand(action='skill'), ActionCommand(action='normal'),
                                   Wait(frames=600)])], log_mode='full'))
    assert out.completed, out.error
    starts = [e.frame for e in out.logs if e.kind == 'state' and e.details['key'] == 'haran.ripping']
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'haran.ripping']
    assert len(starts) == 1 and expiries == [starts[0] + 480]
    normals = [e for e in out.logs if e.kind == 'damage' and e.actor == KEQING and '云来剑法' in e.details['skill']]
    assert normals and all(any(u['name'] == '波乱月白经津·波乱×1' for u in e.details['buff_usages']) for e in normals)
