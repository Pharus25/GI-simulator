"""有乐御簾切：精炼参数、普攻 / 战技增伤与防御力、场上角色造成岩元素伤害后增伤翻倍（15 秒刷新）与到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.uraku_misugiri.mechanics import expire_uraku_misugiri
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.keqing import actions as keqing
from gi_simulator.skills.zhongli import actions as zhongli

KEQING = 10000042
SOURCE = 'weapon:urakumisugiri'


def request(refinement=1):
    return ActionRequest(action=keqing.cast_normal_attack(1), party=[
        PartyMember(character=load_character('keqing'), weapon=load_weapon('urakumisugiri', refinement=refinement)),
        PartyMember(character=load_character('zhongli'))])


def step(r, action, caster=0, active=None):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster,
                                        'active_index': caster if active is None else active})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def boosted(r):
    return r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE).boosted


def bonus(r, damage_type):
    buffs = resolve_member_snapshot(r, 0, damage_type=damage_type).buffs
    return sum(b.damage_bonus for b in buffs if b.name.startswith('有乐御簾切') and damage_type in b.damage_types)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 11514
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tiers_and_boost(refinement):
    normal, skill, defense = (12 + 4 * refinement) / 100, (18 + 6 * refinement) / 100, (15 + 5 * refinement) / 100
    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.defense_percent for b in buffs if b.name.startswith('有乐御簾切')) == pytest.approx(defense)
    assert bonus(r, 'normal') == pytest.approx(normal) and bonus(r, 'skill') == pytest.approx(skill)
    assert bonus(r, 'burst') == 0
    r, _ = step(r, zhongli.cast_skill(), caster=1)
    assert boosted(r)
    assert bonus(r, 'normal') == pytest.approx(2 * normal) and bonus(r, 'skill') == pytest.approx(2 * skill)
    r = expire_uraku_misugiri(r, 'keqing')
    assert not boosted(r) and bonus(r, 'normal') == pytest.approx(normal)


def test_non_triggers():
    # 物理伤害、雷元素伤害不触发。
    r, _ = step(request(), keqing.cast_normal_attack(1))
    r, _ = step(r, keqing.cast_skill())
    r, _ = step(r, zhongli.cast_normal(1), caster=1)
    assert not boosted(r)
    # 后台角色造成的岩元素伤害不触发（本地描述「在场上」；gcsim 不限）。
    r, _ = step(r, zhongli.cast_skill(), caster=1, active=0)
    assert not boosted(r)


def test_battle_refresh_and_expiry():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('keqing'), weapon=load_weapon('urakumisugiri')),
               PartyMember(character=load_character('zhongli'))],
        rotations=[Rotation(steps=[Swap(actor='zhongli'), ActionCommand(actor='zhongli', action='skill'),
                                   Wait(frames=200), Swap(actor='keqing'), ActionCommand(actor='keqing', action='normal'),
                                   Wait(frames=1200)])],
        log_mode='full'))
    assert out.completed, out.error
    refreshes = [e.frame for e in out.logs if e.kind == 'state' and e.details['key'] == 'urakumisugiri.boost']
    expiries = [e.frame for e in out.logs if e.kind == 'state_expire' and e.details['key'] == 'urakumisugiri.boost']
    assert refreshes and expiries == [refreshes[-1] + 900]
    keqing_hits = [e for e in out.logs if e.kind == 'damage' and e.actor == KEQING]
    assert any(u['name'] == '有乐御簾切·强化' for e in keqing_hits for u in e.details['buff_usages'])
