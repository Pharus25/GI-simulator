"""班尼特：固定数据、热情过载、鼓舞领域、突破天赋、命座及按帧战斗的验收用例。"""
import json
import shutil
from pathlib import Path

import pytest
from enka.enums.gi import Element, FightPropType

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.stats import fight_value
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.health import HealthState
from gi_simulator.skills import collect_character_buffs
from gi_simulator.skills.bennett import actions as b
from gi_simulator.skills.bennett.definition import DEFINITION, MECHANISMS
from gi_simulator.skills.bennett.mechanics import expire_bennett
from gi_simulator.skills.bennett.validation import validate_data

ID = 10000032
XQ = 10000025
KOKOMI = 10000054
FIXTURES = Path(__file__).with_name('fixtures') / 'bennett'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['bennett']


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def request(cons=0, *, partner='xingqiu', health=None):
    r = ActionRequest(action=b.cast_skill(), party=[
        PartyMember(character=load_character('bennett'), constellation=cons),
        PartyMember(character=load_character(partner))])
    if health is not None:
        r.health_states = health
    return r


def step(r, action, *, active=0, **kwargs):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active, 'hit': True,
                                        **kwargs})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def base_attack(r):
    return fight_value(r.party[0].character, FightPropType.FIGHT_PROP_BASE_ATTACK)


def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('bennett')
    assert registration.energy_max == 60 and registration.constellation_id == 3201
    resolve(registration.validate_data)(None)


@pytest.mark.parametrize('key', [n for n, c in DEFINITION.components.items() if c.fixed_multiplier is None])
@pytest.mark.parametrize('level', [1, 10, 15])
def test_components_from_pinned_fixture(key, level):
    component = DEFINITION.components[key]
    combat, name, element, _ = component.rule
    skill = b.damage(key, level)
    assert skill.multiplier == pytest.approx(param(combat, name, level) * component.ratio)
    assert skill.element == (Element.NONE if element == 'none' else Element.PYRO)


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/bennett.json'
    data = json.loads(path.read_text())
    data['passive2']['description'] = data['passive2']['description'].replace('50%', '40%')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='passive2'):
        validate_data(tmp_path)


def test_mechanism_ids_unique_and_resolvable():
    ids = [m['id'] for m in MECHANISMS]
    assert len(ids) == len(set(ids))
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_skill_press_and_hold_and_c3_levels():
    _, press = step(request(), b.cast_skill())
    assert [d.breakdown.skill_multiplier for d in press.damages] == [pytest.approx(param('combat2', 'param1'))]
    _, hold = step(request(3), b.cast_skill_hold())
    assert [d.breakdown.skill_multiplier for d in hold.damages] == [
        pytest.approx(param('combat2', n, 13)) for n in ('param2', 'param3')]
    _, ca = step(request(), b.cast_charged_attack())
    assert len(ca.damages) == 2


def test_burst_field_attack_bonus_from_base_attack():
    r, burst = step(request(), b.cast_burst())
    assert burst.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    period = burst.periodic_effects[0]
    assert period.effect_id == 'bennett.field' and period.target == 'active' and period.snapshot
    expected = param('combat3', 'param4') * base_attack(r)
    assert r.character_states[ID].field_attack == pytest.approx(expected)
    r, tick = step(r, b.cast_field_tick(), active=1)
    buff = tick.applied_effects[0]
    assert buff.target_index == 1 and buff.duration == pytest.approx(2.1)
    assert buff.buff.flat_attack == pytest.approx(expected)
    # 首次判定不治疗。
    assert not tick.healings
    with pytest.raises(ValueError, match='field'):
        step(expire_bennett(r, 'field'), b.cast_field_tick())


def test_field_heals_low_health_after_first_tick_and_c1_removes_threshold():
    low = {ID: HealthState(current=5000, maximum=10000), XQ: HealthState(current=5000, maximum=10000)}
    r, _ = step(request(health=low), b.cast_burst())
    r.health_states = low
    r, first = step(r, b.cast_field_tick(), active=1)
    assert not first.healings and not first.applied_effects
    r.health_states = low
    _, second = step(r, b.cast_field_tick(), active=1)
    assert [h.target_id for h in second.healings] == [XQ]
    assert not second.applied_effects
    r1, _ = step(request(1, health=low), b.cast_burst())
    r1.health_states = low
    _, c1 = step(r1, b.cast_field_tick(), active=1)
    expected = (param('combat3', 'param4') + 0.2) * base_attack(r1)
    assert c1.applied_effects[0].buff.flat_attack == pytest.approx(expected)


def test_c2_energy_recharge_below_seventy_percent():
    low = {ID: HealthState(current=5000, maximum=10000)}
    assert [x.name for x in collect_character_buffs(request(2, health=low), 0)] == ['踏破绝境']
    assert not collect_character_buffs(request(2), 0)
    assert not collect_character_buffs(request(1, health=low), 0)


def test_c6_pyro_bonus_only_for_melee_weapons():
    r, _ = step(request(6), b.cast_burst())
    _, sword = step(r, b.cast_field_tick(), active=1)
    assert sword.applied_effects[0].buff.elemental_damage_bonus[Element.PYRO] == pytest.approx(0.15)
    r, _ = step(request(6, partner='sangonomiyakokomi'), b.cast_burst())
    _, catalyst = step(r, b.cast_field_tick(), active=1)
    assert not catalyst.applied_effects[0].buff.elemental_damage_bonus


# ---- 按帧战斗 -------------------------------------------------------------------------------------

def battle(cons, steps, seed=0, health=None):
    r = BattleRequest(party=[PartyMember(character=load_character('bennett'), constellation=cons),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected', seed=seed,
                      equipment_states={ID: {'energy': 60}}, health_states=health or {})
    return simulate_battle(r)


def act(action):
    return ActionCommand(action=action)


def test_battle_field_thirteen_ticks_and_buff_window():
    out = battle(0, [act('burst'), Swap(actor='xingqiu'), Wait(frames=800)])
    assert out.completed, out.error
    ticks = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'field_tick']
    assert ticks == [34 + 60 * i for i in range(13)]


def test_battle_skill_cooldown_a1_and_a4():
    out = battle(0, [act('skill'), Wait(frames=300), act('burst'), act('skill')])
    assert out.completed, out.error
    ready = [e.details['ready_frame'] for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill']
    second = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill'][1]
    # 突破一：300 × 0.8 = 240 帧；在领域加成中再减半为 120 帧。
    assert ready[0] == 14 + 240 and ready[1] == second + 14 + 120
    spawns = [e for e in out.logs if e.kind == 'particles_spawn']
    assert len(spawns) == 2 and all(e.details['count'] in (2, 3) for e in spawns)
    pickup = [e for e in out.logs if e.kind == 'particles_pickup']
    assert pickup[0].frame - spawns[0].frame == 80


def test_battle_field_heals_low_health_active():
    out = battle(0, [act('burst'), Swap(actor='xingqiu'), Wait(frames=200)],
                 health={XQ: {'current': 3000, 'maximum': 10222}})
    assert out.completed, out.error
    heals = [e.frame for e in out.logs if e.kind == 'healing']
    assert heals and heals[0] == 94


# ---- 二段蓄力与四命追击 ---------------------------------------------------------------------------

def test_skill_hold_level_two_and_c4_followup_damage():
    _, hold2 = step(request(), b.cast_skill_hold_2())
    assert [d.breakdown.skill_multiplier for d in hold2.damages] == [
        pytest.approx(param('combat2', n)) for n in ('param4', 'param5', 'param6')]
    with pytest.raises(ValueError, match='constellation 4'):
        step(request(3), b.cast_skill_hold(hold_c4=1))
    _, c4 = step(request(4), b.cast_skill_hold(hold_c4=1))
    hits = [d.breakdown.skill_multiplier for d in c4.damages]  # 四命已过三命：战技 13 级
    assert hits == [pytest.approx(param('combat2', 'param2', 13)), pytest.approx(param('combat2', 'param3', 13)),
                    pytest.approx(param('combat2', 'param3', 13) * 1.35)]
    assert b.damage('skill_hold_c4_followup').name == '热情过载 · 四命追击'


def damage_frames(out, prefix):
    return [e.frame for e in out.logs if e.kind == 'damage' and e.details['skill'].startswith(prefix)]


def test_battle_skill_hold_level_two_frames_cooldown_and_a4_no_launch():
    out = battle(0, [act('skill_hold_2'), act('normal')])
    assert out.completed, out.error
    assert damage_frames(out, '热情过载') == [112, 121, 166]
    normal = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'normal_attack_1']
    assert normal == [343]
    ready = [e.details['ready_frame'] for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill']
    assert ready == [110 + 480]  # 突破一：600 × 0.8
    # 领域加成中：冷却再减半，且不击飞班尼特，动作缩短为 175 帧。
    out = battle(0, [act('burst'), act('skill_hold_2'), act('normal')])
    assert out.completed, out.error
    start = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill_hold_2'][0]
    normal = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'normal_attack_1']
    assert normal == [start + 175]
    ready = [e.details['ready_frame'] for e in out.logs if e.kind == 'cooldown' and e.details['action'] == 'skill']
    assert ready == [start + 110 + 240]


def test_battle_skill_hold_c4_followup_and_particles():
    out = battle(4, [act('skill_hold[hold_c4=1]'), act('normal'), Wait(frames=200)])
    assert out.completed, out.error
    assert damage_frames(out, '热情过载') == [45, 57, 94]
    spawns = [e for e in out.logs if e.kind == 'particles_spawn']
    assert [e.details['count'] for e in spawns] == [3]  # 蓄力产球 1.5 秒一次
    normal = [e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'normal_attack_1']
    assert normal == [107]
    assert not battle(3, [act('skill_hold[hold_c4=1]')]).completed
    assert not battle(4, [act('skill_hold[hold_c4=2]')]).completed
    # 不带参数时没有追击，四命也一样。
    out = battle(4, [act('skill_hold'), act('normal')])
    assert damage_frames(out, '热情过载') == [45, 57]
    assert [e.frame for e in out.logs if e.kind == 'action_start'] == [0, 98]
