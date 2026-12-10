"""阿蕾奇诺：固定数据、生命之契、红死之宴、血偿勒令、厄月将升、命座与按帧战斗。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.health import initialize_health
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.skills.arlecchino import actions as ar
from gi_simulator.skills.arlecchino import mechanics
from gi_simulator.skills.arlecchino.definition import DEFINITION, MECHANISMS
from gi_simulator.models.actions import HitContext
from gi_simulator.skills.arlecchino.models import ArlecchinoHitInputs, ArlecchinoState
from gi_simulator.skills.arlecchino.validation import validate_data

ID = 10000096
BENNETT = 10000032
FIXTURES = Path(__file__).with_name('fixtures') / 'arlecchino'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['arlecchino']
BUILD = artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='pyro_damage_bonus', circlet='crit_rate'),
                             substats={'attack_percent': 20})


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, bond_ratio=0.0, ascension=6):
    character = load_character('arlecchino').model_copy(update={'ascension': ascension})
    r = ActionRequest(action=ar.cast_skill(), party=[
        PartyMember(character=character, constellation=cons, artifacts=BUILD),
        PartyMember(character=load_character('bennett'))])
    r = initialize_health(r)
    health = r.health_states[ID]
    health.bond = bond_ratio * health.maximum
    return r


def step(r, action, caster=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def bond(r):
    return r.health_states[ID].bond_ratio


def stat(r, key):
    return resolve_member_stats(r, 0)[key]


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('arlecchino')
    assert registration.energy_max == 60 and registration.constellation_id == 9601
    assert DEFINITION.talent_level('combat1', 10, 3, 'base') == 13 and DEFINITION.talent_level('combat2', 10, 3, 'base') == 10
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key', [k for k, c in DEFINITION.components.items() if c.fixed_multiplier is None])
def test_components_from_pinned_fixture(key):
    combat, name, _, _ = DEFINITION.components[key].rule
    assert ar.damage(key, level=10).multiplier == pytest.approx(param(combat, name))


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/constellations/arlecchino.json'
    data = json.loads(path.read_text())
    data['c6']['description'] = data['c6']['description'].replace('700%', '600%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='c6'):
        validate_data(tmp_path)


def test_bond_of_life_settlement_and_cap():
    r = request()
    maximum = r.health_states[ID].maximum
    r = request(bond_ratio=2.0)
    assert bond(r) == pytest.approx(2)
    with pytest.raises(ValueError):
        r.health_states[ID].model_validate({'current': 1, 'maximum': 1, 'bond': 2.5})
    from gi_simulator.engine.health import apply_health_changes
    from gi_simulator.models.health import HealthChange
    r = request(bond_ratio=0.5)
    r.health_states[ID].current = maximum / 2
    r, events, _ = apply_health_changes(r, [HealthChange(source_id=ID, target_id=ID, amount=maximum * 0.3, reason='healing')])
    # 治疗先抵消生命之契：0.3 的治疗全部用于抵消，生命值不变。
    assert bond(r) == pytest.approx(.2) and r.health_states[ID].current == pytest.approx(maximum / 2)
    assert (events[0].bond_before, events[0].bond_after) == (pytest.approx(maximum * .5), pytest.approx(maximum * .2))
    r, _, _ = apply_health_changes(r, [HealthChange(source_id=ID, target_id=ID, amount=maximum * 3, reason='bond')])
    assert bond(r) == pytest.approx(2)


def test_skill_directive_and_charged_absorb():
    r, skill = step(request(), ar.cast_skill())
    assert [d.breakdown.skill_multiplier for d in skill.damages] == [pytest.approx(param('combat2', 'param1')),
                                                                     pytest.approx(param('combat2', 'param2'))]
    assert state(r).directive and state(r).directive_level == 1 and state(r).limit
    assert {e.key for e in skill.state_events} == {'arlecchino.directive', 'arlecchino.directive_upgrade', 'arlecchino.limit'}
    assert [p.effect_id for p in skill.periodic_effects] == ['arlecchino.directive']
    _, tick = step(r, ar.cast_directive_tick())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param3'))
    r, charged = step(r, ar.cast_charged_attack())
    assert bond(r) == pytest.approx(.65) and not state(r).directive
    # 结：130%，但不超过战技窗口剩余的 145% − 65% = 80%。
    r, _ = step(r, ar.cast_skill())
    r = mechanics.expire_arlecchino(r, 'directive_upgrade')
    assert state(r).directive_level == 2
    r, _ = step(r, ar.cast_charged_attack())
    assert bond(r) == pytest.approx(.65 + 1.3)  # 再次施放战技重新计算上限
    assert ArlecchinoState.model_validate_json(state(r).model_dump_json()) == state(r)


def test_limit_caps_bond_within_window():
    r, _ = step(request(), ar.cast_skill())
    r = mechanics.expire_arlecchino(r, 'directive_upgrade')
    r, _ = step(r, ar.cast_charged_attack())
    assert bond(r) == pytest.approx(1.3)
    state(r).directive, state(r).directive_level = True, 2  # 同一窗口内的第二枚结
    r, _ = step(r, ar.cast_charged_attack())
    assert bond(r) == pytest.approx(1.45)


def test_masque_normal_attack_bonus_and_consumption():
    plain_r = request(bond_ratio=.29)
    _, plain = step(plain_r, ar.cast_normal_attack(1))
    assert plain.damages[0].breakdown.additive_base_damage == 0 and bond(plain_r) == pytest.approx(.29)
    r = request(bond_ratio=.8)
    after, normal = step(r, ar.cast_normal_attack(4))
    atk = stat(r, 'attack')
    first, second = (d.breakdown.additive_base_damage for d in normal.damages)
    assert first == pytest.approx(param('combat1', 'param12') * .8 * atk)
    assert second == pytest.approx(param('combat1', 'param12') * .8 * .925 * atk)  # 第一段命中后消耗 7.5%
    assert bond(after) == pytest.approx(.8 * .925 ** 2)
    _, c1 = step(request(cons=1, bond_ratio=.8), ar.cast_normal_attack(1))
    assert c1.damages[0].breakdown.additive_base_damage == pytest.approx((param('combat1', 'param12') + 1) * .8 * atk)
    # 0.03 秒消耗间隔：按帧战斗逐段确认；未通过的一段照常追加伤害但不消耗。
    gated = request(bond_ratio=.8).model_copy(update={'hit_contexts': [
        HitContext(), HitContext(character_inputs={ID: ArlecchinoHitInputs(consume_ready=False)})]})
    after, normal = step(gated, ar.cast_normal_attack(4))
    assert bond(after) == pytest.approx(.8 * .925)
    # 重击不追加伤害也不消耗。
    after, charged = step(request(bond_ratio=.8), ar.cast_charged_attack())
    assert charged.damages[0].breakdown.additive_base_damage == 0 and bond(after) == pytest.approx(.8)


def test_burst_absorbs_heals_through_bond_and_c6():
    r, _ = step(request(), ar.cast_skill())
    r.health_states[ID].current = r.health_states[ID].maximum * .5
    r, burst = step(r, ar.cast_burst())
    atk = stat(r, 'attack')
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    heal = burst.healings[0].healing
    maximum = r.health_states[ID].maximum
    assert heal.flat == pytest.approx(1.5 * .65 * maximum)
    assert heal.amount == pytest.approx((1.5 * .65 * maximum + 1.5 * atk) * (1 + heal.healing_bonus))
    assert bond(r) == 0
    assert r.health_states[ID].current == pytest.approx(min(maximum, maximum * .5 + heal.amount - .65 * maximum))
    _, c6 = step(request(cons=6, bond_ratio=1.0), ar.cast_burst())
    assert c6.damages[0].breakdown.additive_base_damage == pytest.approx(7 * 1.0 * stat(request(), 'attack'))


def test_only_burst_heals_arlecchino():
    from gi_simulator.skills.bennett import actions as bn
    from gi_simulator.skills.bennett.mechanics import initialize_state
    r = request(bond_ratio=.5)
    maximum = r.health_states[ID].maximum
    r.health_states[ID].current = maximum * .5
    initialize_state(r)
    r, _ = step(r, bn.cast_burst(), caster=1)
    r, _ = step(r, bn.cast_field_tick(), caster=1)  # 首次判定不治疗
    after, tick = step(r, bn.cast_field_tick(), caster=1)  # 阿蕾奇诺在场：鼓舞领域治疗当前场上角色
    assert tick.healings and tick.healings[0].target_id == ID and tick.healings[0].healing.amount == 0
    assert bond(after) == pytest.approx(.5) and after.health_states[ID].current == pytest.approx(maximum * .5)


def test_passive_pyro_bonus_and_c6_crit():
    buffs = mechanics.collect_buffs(request(), 0)
    assert [b.elemental_damage_bonus for b in buffs][0]
    r, skill = step(request(cons=6), ar.cast_skill())
    assert state(r).c6 and not state(r).c6_ready
    crit = [b for b in mechanics.collect_buffs(r, 0) if b.crit_rate]
    assert crit and set(crit[0].damage_types) == {'normal', 'burst'}
    r, again = step(r, ar.cast_skill())
    assert not [e for e in again.state_events if e.key == 'arlecchino.c6']  # 15 秒内不再触发
    assert mechanics.expire_arlecchino(r, 'c6_icd').character_states[ID].c6_ready


# ---- 按帧战斗 ----------------------------------------------------------------------------

def battle(steps, cons=0):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('arlecchino'), constellation=cons, artifacts=BUILD),
               PartyMember(character=load_character('bennett'))],
        rotations=[Rotation(steps=steps)], log_mode='full', seed=1))


def damages(out, action):
    return [e for e in out.logs if e.kind == 'damage' and e.actor == ID and e.details.get('action') == action]


def starts(out, action):
    return [e.frame for e in out.logs if e.kind == 'action_start' and e.actor == ID and e.details['action'] == action]


def test_battle_directive_ticks_and_absorb():
    out = battle([ActionCommand(action='skill'), Wait(frames=700)])
    assert out.completed, out.error
    assert [e.frame for e in damages(out, 'directive_tick')] == [38 + 300, 38 + 600]
    out = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=400)])
    assert out.completed, out.error
    assert not damages(out, 'directive_tick')  # 已回收
    assert out.final_state['health'][str(ID)]['bond'] > 0


def test_battle_charged_after_normal_and_masque_cooldown():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack'),
                  ActionCommand(action='normal_attack_1'), ActionCommand(action='charged_attack'), Wait(frames=60)])
    assert out.completed, out.error
    second = starts(out, 'charged_attack')[1]
    assert [e.frame for e in damages(out, 'charged_attack')][1] == second + 37 - 12
    assert all(e.details['element'] == 'pyro' for e in damages(out, 'normal_attack_1'))
    reductions = [e for e in out.logs if e.kind == 'cooldown' and e.actor == ID and e.details.get('reduced') == 48]
    assert len(reductions) == 1


def test_battle_burst_resets_skill_and_c2_c4():
    out = battle([ActionCommand(action='skill'), ActionCommand(action='burst'), Wait(frames=200)], cons=4)
    assert out.completed, out.error
    burst = starts(out, 'burst')[0]
    assert [e.frame for e in damages(out, 'burst')] == [burst + 110]
    assert any(e.kind == 'cooldown' and e.frame == burst + 107 and e.details['action'] == 'skill' for e in out.logs)
    assert any(e.kind == 'energy' and e.actor == ID and e.details.get('reason') == '「此后，你们须相爱相护…」' for e in out.logs)
    out = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack'), Wait(frames=100)], cons=2)
    assert out.completed, out.error
    absorb = starts(out, 'charged_attack')[0] + 12
    assert [e.frame for e in damages(out, 'c2_bloodfire')] == [absorb + 50]


def test_charged_early_cancel_only_absorbs_and_needs_dash_or_jump():
    # gcsim charge[early_cancel=1]：第 12 帧回收勒令，不出手攻击，13 帧后（紧接普攻为 1 帧）接冲刺或跳跃。
    r, charged = step(request(), ar.cast_skill())
    r, charged = step(r, ar.cast_charged_attack(early_cancel=True))
    assert not charged.damages and bond(r) > 0
    out = battle([ActionCommand(action='skill'), ActionCommand(action='charged_attack[early_cancel=1]'),
                  ActionCommand(action='dash'), Wait(frames=400)])
    assert out.completed, out.error
    charge = starts(out, 'charged_attack')[0]
    assert starts(out, 'dash') == [charge + 13]
    assert not damages(out, 'charged_attack') and not damages(out, 'directive_tick')
    assert out.final_state['health'][str(ID)]['bond'] > 0
    out = battle([ActionCommand(action='normal_attack_1'), ActionCommand(action='charged_attack[early_cancel=1]'),
                  ActionCommand(action='jump'), Wait(frames=60)])
    assert out.completed, out.error
    assert starts(out, 'jump') == [starts(out, 'charged_attack')[0] + 1]
    for nxt in ('normal', 'skill'):
        out = battle([ActionCommand(action='charged_attack[early_cancel=1]'), ActionCommand(action=nxt)])
        assert not out.completed and 'dash or jump' in out.error
    out = battle([ActionCommand(action='charged_attack[early_cancel=1]'), Swap(actor='bennett')])
    assert not out.completed and 'dash or jump' in out.error
