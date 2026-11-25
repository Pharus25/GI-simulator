"""娜维娅：固定数据、裂晶弹片与玫瑰晶弹、流涌之刃、炮击、突破天赋、命座与按帧战斗（含长按吸取晶片）。"""
import json
import shutil
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, ActionTiming, BattleRequest, PartyMember, PickUpCrystallize,
                          Rotation, Skill, Wait, apply_action_result, calculate_action, load_character, simulate_battle)
from gi_simulator.extensions.registry import character_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, ShieldEvent
from gi_simulator.skills.navia import actions as navia
from gi_simulator.skills.navia import mechanics
from gi_simulator.skills.navia.definition import DEFINITION, MECHANISMS, cannon_offsets
from gi_simulator.skills.navia.models import NaviaState
from gi_simulator.skills.navia.validation import validate_data

ID = 10000091
ZHONGLI = 10000030
FIXTURES = Path(__file__).with_name('fixtures') / 'navia'
TALENTS = json.loads((FIXTURES / 'stats/talents.json').read_text())['navia']
TEAM = ('navia', 'xiangling', 'bennett', 'zhongli')


def param(combat, name, level=10):
    return TALENTS[combat][name][level - 1]


def party(cons=0, team=TEAM):
    return [PartyMember(character=load_character(k), constellation=cons if k == 'navia' else 0) for k in team]


def request(cons=0, team=TEAM, **state):
    r = ActionRequest(action=navia.cast_skill(), party=party(cons, team))
    r.character_states[ID] = NaviaState(**state)
    return r


def step(r, action, caster=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': caster, 'active_index': caster, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.character_states[ID]


def buffs(damage):
    return {u.name: u.values for u in damage.buff_usages}


# ---- 数据 ------------------------------------------------------------------------------------

def test_fixture_validation_and_registration():
    validate_data(FIXTURES)
    registration = character_registration('navia')
    assert registration.energy_max == 60 and registration.constellation_id == 9101
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])
    assert DEFINITION.talent_upgrades == {'combat2': 3, 'combat3': 5}


@pytest.mark.parametrize('key', list(DEFINITION.components))
def test_components_from_pinned_fixture(key):
    component = DEFINITION.components[key]
    combat, name, _, _ = component.rule
    assert navia.damage(key, level=10).multiplier == pytest.approx(param(combat, name) * component.ratio)


def test_shot_ratios_and_cannon_schedule():
    assert [DEFINITION.components[f'shot_{n}'].ratio for n in (5, 7, 9, 11)] == [1.2, 1.4, 1.666, 2.0]
    # gcsim：首发 0，之后 42/48/42 帧循环，不超过 720 帧，共 17 发。
    offsets = cannon_offsets()
    assert len(offsets) == 17 and offsets[:5] == [0, 42, 90, 132, 174] and offsets[-1] == 702


def test_validation_rejects_changed_assumptions(tmp_path):
    shutil.copytree(FIXTURES, tmp_path, dirs_exist_ok=True)
    path = tmp_path / 'ChineseSimplified/talents/navia.json'
    data = json.loads(path.read_text())
    data['combat2']['description'] = data['combat2']['description'].replace('5/7/9/11', '5/7/9/12')
    path.write_text(json.dumps(data, ensure_ascii=False))
    with pytest.raises(ValueError, match='combat2'):
        validate_data(tmp_path)


# ---- 裂晶弹片 --------------------------------------------------------------------------------

def test_shrapnel_from_crystallize_shields_lunar_crystallize_and_cap():
    r = request()
    effects = mechanics.ActionEffects()
    mechanics.on_event(r, ShieldEvent(source_id=ZHONGLI, target_id=ZHONGLI, absorption=1, duration=15,
                                      shield_type='crystallize', element='pyro'), effects)
    # 角色自身的护盾（钟离玉璋护盾）不积攒弹片。
    mechanics.on_event(r, ShieldEvent(source_id=ZHONGLI, target_id=ZHONGLI, absorption=1, duration=20), effects)
    assert state(r).shrapnel == 1
    mechanics.on_event(r, ReactionEvent(source_id=ZHONGLI, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=['hydro', 'geo']), effects)
    mechanics.on_event(r, ReactionEvent(source_id=ZHONGLI, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=['hydro', 'geo']), effects)
    assert state(r).shrapnel == 2 and not state(r).lunar_gain_ready  # 月结晶 1 秒一次
    assert [(e.key, e.duration) for e in effects.state_events] == [('navia.lunar_gain', 1)]
    state(r).shrapnel = 6
    mechanics.on_event(r, ShieldEvent(source_id=ID, shield_type='crystallize', element='hydro'), effects)
    assert state(r).shrapnel == 6


# ---- 显式动作 --------------------------------------------------------------------------------

@pytest.mark.parametrize('count, shots', [(0, 5), (1, 7), (2, 9), (3, 11), (5, 11)])
def test_skill_consumes_shrapnel_into_shots(count, shots):
    r, result = step(request(shrapnel=count), navia.cast_skill())
    (shot,) = result.damages
    ratio = {5: 1.2, 7: 1.4, 9: 1.666, 11: 2.0}[shots]
    assert shot.breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1') * ratio)
    s = state(r)
    assert s.shrapnel == 0 and s.fired == count and s.a1
    excess = buffs(shot).get('裂晶弹片·超出3枚')
    assert (excess or {}).get('damage_bonus', 0) == pytest.approx(.15 * max(0, count - 3))


def test_c1_c2_c6_on_shot():
    r, result = step(request(cons=6, shrapnel=5), navia.cast_skill())
    used = buffs(result.damages[0])
    assert used['总指挥的乘胜追击'] == {'crit_rate': pytest.approx(.36)}
    assert used['刺玫会长的灵活手腕'] == {'crit_damage': pytest.approx(.9)}
    assert state(r).shrapnel == 2 and state(r).c2_ready  # 六命返还超出 3 枚的部分
    assert [e.amount for e in result.energy_events if e.reason == '淑女的距离感守则'] == [9]
    # 战技三命 +3 级。
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param1', 13) * 2)
    _, low = step(request(cons=2, shrapnel=1), navia.cast_skill())
    assert buffs(low.damages[0])['总指挥的乘胜追击'] == {'crit_rate': pytest.approx(.12)}
    assert [e.amount for e in low.energy_events if e.reason == '淑女的距离感守则'] == [3]
    _, none = step(request(cons=0, shrapnel=3), navia.cast_skill())
    assert not none.energy_events and '总指挥的乘胜追击' not in buffs(none.damages[0])


def test_arkhe_uses_the_shot_shrapnel():
    r, _ = step(request(shrapnel=4), navia.cast_skill())
    r, result = step(r, navia.cast_arkhe())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat2', 'param5'))
    assert buffs(result.damages[0])['裂晶弹片·超出3枚'] == {'damage_bonus': pytest.approx(.15)}
    assert result.damages[0].breakdown.damage_bonus_multiplier == pytest.approx(1.15)


def test_a1_geo_conversion_and_bonus():
    r = request()
    _, plain = step(r, navia.cast_normal(1))
    r, _ = step(r, navia.cast_skill())
    _, infused = step(r, navia.cast_normal(3))
    assert len(infused.damages) == 3
    assert all(d.buff_usages and buffs(d)['不明流通渠道'] == {'damage_bonus': pytest.approx(.4)} for d in infused.damages)
    assert '不明流通渠道' not in buffs(plain.damages[0])
    r = mechanics.expire_navia(r, 'a1')
    _, after = step(r, navia.cast_normal(1))
    assert '不明流通渠道' not in buffs(after.damages[0])


@pytest.mark.parametrize('team, stacks', [(TEAM, 2), (('navia', 'xiangling', 'zhongli'), 1), (('navia', 'zhongli'), 0)])
def test_a4_attack_per_party_element(team, stacks):
    found = mechanics.collect_buffs(request(team=team), 0)
    assert [b.attack_percent for b in found] == ([pytest.approx(.2 * stacks)] if stacks else [])
    assert mechanics.collect_buffs(request(team=team), 1) == []


def test_burst_gains_shrapnel_with_interval_and_c4_shred():
    r, result = step(request(cons=4), navia.cast_burst())
    assert result.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param1'))
    assert state(r).shrapnel == 1 and not state(r).burst_gain_ready
    assert [e.effect_id for e in result.applied_effects] == ['navia.c4']
    r, tick = step(r, navia.cast_cannon())
    assert tick.damages[0].breakdown.skill_multiplier == pytest.approx(param('combat3', 'param2'))
    assert state(r).shrapnel == 1  # 2.4 秒一次
    r, _ = step(mechanics.expire_navia(r, 'burst_gain'), navia.cast_cannon())
    assert state(r).shrapnel == 2


def test_expiry_and_roundtrip():
    r = request(a1=True, burst_gain_ready=False, lunar_gain_ready=False, shrapnel=3)
    for key in mechanics.EXPIRY_KEYS:
        r = mechanics.expire_navia(r, key)
    assert state(r) == NaviaState(shrapnel=3)
    with pytest.raises(ValueError, match='Unknown'):
        mechanics.expire_navia(r, 'missing')
    s = NaviaState(shrapnel=4, fired=2, blade_shrapnel=1, c2_ready=True)
    assert NaviaState.model_validate_json(s.model_dump_json()) == s
    with pytest.raises(ValueError):
        NaviaState(shrapnel=7)


# ---- 按帧战斗 --------------------------------------------------------------------------------

def battle(steps, cons=0, seed=5, team=TEAM, **kwargs):
    return simulate_battle(BattleRequest(party=party(cons, team), damage_mode='expected', seed=seed,
                                         rotations=[Rotation(steps=steps)], **kwargs))


def damage_frames(result, prefix):
    return [log.frame for log in result.logs if log.kind == 'damage' and log.actor == ID
            and log.details['action'].startswith(prefix)]


def starts(result, action, actor=ID):
    return [log.frame for log in result.logs if log.kind == 'action_start' and log.actor == actor
            and log.details.get('action') == action]


def hydro(frame=None):
    command = ActionCommand(actor='navia', action=Skill(name='hydro', element='hydro', multiplier=0),
                            timing=ActionTiming(duration_frames=0, hit_frames=[0], aura_units=1, icd_frames=0))
    command.start_frame = frame
    return command


def test_battle_burst_cannons_and_energy():
    result = battle([ActionCommand(action='burst'), Wait(frames=900)])
    assert result.completed, result.error
    assert damage_frames(result, 'burst') == [104]
    assert starts(result, 'cannon') == [154 + o for o in cannon_offsets()]
    assert damage_frames(result, 'cannon') == [154 + o + 9 for o in cannon_offsets()]
    assert result.final_state['cooldowns'][f'{ID}.burst'] == 900


def test_battle_press_skill_two_charges_arkhe_and_particles():
    steps = [ActionCommand(action='skill'), ActionCommand(action='skill'), Wait(frames=500)]
    result = battle(steps)
    assert result.completed, result.error
    assert damage_frames(result, 'skill') == [20, 60]
    # 流涌之刃：射击（第 11 帧）后 64 帧命中；第二次射击时仍在 7 秒冷却中。
    assert damage_frames(result, 'arkhe') == [75]
    spawns = [log for log in result.logs if log.kind == 'particles_spawn' and log.actor == ID]
    assert [log.frame for log in spawns] == [20, 60] and {log.details['count'] for log in spawns} <= {3, 4}
    # 两次可用次数：冷却自射击时开始，第一次使用后仍可再用，两次用完后在首次射击 540 帧后恢复一次。
    assert [log.details['ready_frame'] for log in result.logs if log.kind == 'cooldown' and log.actor == ID] == [0, 11 + 540]


def test_battle_hold_pulls_shards_into_shrapnel():
    # 水附着后点按晶弹（第 20 帧命中）触发结晶，晶片第 43 帧生成、第 74 帧起可拾取；长按第 12 帧吸取，8 帧后到达。
    steps = [hydro(), ActionCommand(action='skill'), Wait(frames=20), ActionCommand(action='skill_hold'),
             Wait(frames=200)]
    result = battle(steps, cons=2)
    assert result.completed, result.error
    picks = [x for x in result.reaction_outputs if x['kind'] == 'crystallize_pickup']
    assert [(x['frame'], x['target_id']) for x in picks] == [(80, ID)]
    # 弹片：吸取的晶片 1 枚 + 点按射击的二命支援炮击命中 1 枚（炮击积攒，gcsim 同）→ 9 枚晶弹。
    shot = next(log for log in result.logs if log.kind == 'damage' and log.details['action'] == 'skill_hold')
    assert shot.frame == 60 + 50 and '9枚' in shot.details['skill']
    # 二命：射击命中 30 帧后降下一次支援炮击（视为元素爆发伤害）。
    assert damage_frames(result, 'c2_cannon') == [20 + 30, 110 + 30]


def test_battle_shard_too_late_for_hold_is_not_pulled():
    steps = [hydro(), ActionCommand(action='skill'), ActionCommand(action='skill_hold'), Wait(frames=60),
             PickUpCrystallize()]
    result = battle(steps)
    assert result.completed, result.error
    # 长按第 40 帧开始，第 52 帧吸取时晶片尚未生成（第 43 帧生成但 74 帧才可拾取）；之后由指令拾取。
    picks = [x for x in result.reaction_outputs if x['kind'] == 'crystallize_pickup']
    assert [x['frame'] for x in picks] == [40 + 71 + 60]
    assert result.final_state['characters'][str(ID)]['shrapnel'] == 1


def test_battle_full_shrapnel_lengthens_skill_and_c1_reduces_burst_cooldown():
    states = {ID: NaviaState(shrapnel=3)}
    result = battle([ActionCommand(action='burst'), ActionCommand(action='skill'), Wait(frames=60)], cons=1,
                    character_states=states)
    assert result.completed, result.error
    skill = next(log for log in result.logs if log.kind == 'action_start' and log.details.get('action') == 'skill')
    assert skill.details['timing']['duration_frames'] == 41
    assert skill.details['timing']['transition_frames']['dash'] == 26
    # 爆发冷却 900 帧，一命消耗 3 枚缩短 3 秒。
    assert result.final_state['cooldowns'][f'{ID}.burst'] == 900 - 180


def test_battle_snapshots_follow_gcsim_and_pickup_takes_no_time():
    steps = [ActionCommand(action='skill'), PickUpCrystallize(), ActionCommand(action='normal'),
             ActionCommand(action='normal'), ActionCommand(action='normal'), Wait(frames=60)]
    result = battle(steps)
    assert result.completed, result.error
    # 拾取指令不耗时，也不打断衔接：普攻按战技 → 普攻的 38 帧开始。
    assert starts(result, 'normal_attack_1') == [38]
    frozen = [(log.frame, log.details['action']) for log in result.logs if log.kind == 'stat_snapshot' and log.actor == ID]
    n3 = starts(result, 'normal_attack_3')[0]
    # 晶弹在射击时（第 11 帧）锁定面板，普攻第三段在第 29 帧锁定。
    assert frozen == [(11, 'skill'), (n3 + 29, 'normal_attack_3')]
