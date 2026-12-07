"""猎人之径：精炼全元素伤害加成、重击触发无休止的狩猎（12 次/10 秒，12 秒冷却）与精通转重击基础伤害。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, AppliedEffect, BattleRequest, Buff, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.catalog.references import resolve_character_id
from gi_simulator.engine.effects import apply_effects
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.hunters_path.mechanics import expire_hunters_path
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.ganyu import actions as ganyu
from gi_simulator.skills.tighnari import actions as tighnari

TIGHNARI = resolve_character_id('tighnari')
GANYU = resolve_character_id('ganyu')
SOURCE = 'weapon:hunterspath'


def request(refinement=1):
    return ActionRequest(action=tighnari.cast_charged_attack(), party=[
        PartyMember(character=load_character('tighnari'), weapon=load_weapon('hunterspath', refinement=refinement)),
        PartyMember(character=load_character('ganyu'), weapon=load_weapon('hunterspath', refinement=refinement)),
    ])


def step(r, action, *, caster=0, active=0, hit=True):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': active, 'hit': hit})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r, char_id=TIGHNARI):
    return r.equipment_states.get(char_id, EquipmentState()).effect(SOURCE)


def _hunt_usages(result):
    return [u for d in result.damages for u in d.buff_usages if u.name == '猎人之径·无休止的狩猎']


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 15511
    for refinement in range(1, 6):
        load_weapon('hunterspath', refinement=refinement)
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_elemental_bonus_and_tireless_hunt_flow(refinement):
    elem_bonus = (9 + 3 * refinement) / 100
    ratio = (120 + 40 * refinement) / 100

    r = request(refinement)
    buffs = resolve_member_snapshot(r, 0).buffs
    assert sum(b.all_elemental_damage_bonus for b in buffs if b.name == '猎人之径') == pytest.approx(elem_bonus)

    # 未命中与普攻不触发
    r, res = step(r, tighnari.cast_charged_attack(), hit=False)
    assert not state(r).active and _hunt_usages(res) == []
    r, res = step(r, tighnari.cast_normal_attack(1))
    assert not state(r).active and _hunt_usages(res) == []

    # 首次重击命中激活无休止的狩猎（gcsim：触发当次不加伤），后续每段重击消耗 1 次
    # 提纳里满蓄力重击包含花筥箭 + 4 枚藏蕴花矢 = 5 段重击命中：第 1 段激活，第 2～5 段吃满并消耗 4 次剩 8 次
    em = resolve_member_stats(r, 0)['elemental_mastery']
    r, res = step(r, tighnari.cast_charged_attack())
    usages = _hunt_usages(res)
    assert len(usages) == 4
    assert all(u.values['additive_base_damage'] == pytest.approx(em * ratio) for u in usages)
    assert state(r).active and state(r).charges == 8 and not state(r).ready
    assert not state(r, GANYU).active

    # 普攻不消耗次数
    r, res = step(r, tighnari.cast_normal_attack(1))
    assert state(r).charges == 8 and _hunt_usages(res) == []

    # 再打两轮（共 10 段重击），第 2 轮吃 5 次剩 3 次，第 3 轮吃 3 次后耗尽且冷却中不再触发
    r, res = step(r, tighnari.cast_charged_attack())
    assert len(_hunt_usages(res)) == 5 and state(r).charges == 3
    r, res = step(r, tighnari.cast_charged_attack())
    assert len(_hunt_usages(res)) == 3 and not state(r).active and state(r).charges == 0 and not state(r).ready

    # 12 秒冷却结束后再次触发
    r = expire_hunters_path(r, 'tighnari', 'icd')
    assert state(r).ready
    r, res = step(r, tighnari.cast_charged_attack())
    assert len(_hunt_usages(res)) == 4 and state(r).charges == 8


def test_uses_live_em_with_buffs_and_expiry():
    r = request(1)
    r, _ = step(r, tighnari.cast_charged_attack())
    em_base = resolve_member_stats(r, 0)['elemental_mastery']
    effect = AppliedEffect(effect_id='test.em', source_id=TIGHNARI, target='member', target_index=0,
                           buff=Buff(name='精通测试', elemental_mastery=200))
    r_buffed = apply_effects(r, [effect])
    _, res_buffed = step(r_buffed, tighnari.cast_charged_attack())
    usages = _hunt_usages(res_buffed)
    assert usages[0].values['additive_base_damage'] == pytest.approx((em_base + 200) * 1.60)

    expired = expire_hunters_path(r, 'tighnari', 'hunt')
    assert not state(expired).active and state(expired).charges == 0


def test_battle_hunt_and_expiry():
    party = [PartyMember(character=load_character('tighnari'), weapon=load_weapon('hunterspath'))]
    steps = [
        ActionCommand(action='charged_attack[hold=2]'),
        ActionCommand(action='charged_attack[hold=2]'),
        Wait(frames=780),
    ]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    expiries = [e.details['key'] for e in out.logs if e.kind == 'state_expire']
    assert 'hunterspath.hunt' in expiries
    assert 'hunterspath.icd' in expiries
