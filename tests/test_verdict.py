"""裁断：精炼参数、常驻攻击力、约印的获取（结晶晶片 / 月结晶限频）与上限、元素战技增伤、0.2 秒后移除与按帧到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionTiming, PickUpCrystallize, Skill, ActionRequest, BattleRequest, PartyMember, Rotation, ShieldEvent, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.verdict.definition import MECHANISMS
from gi_simulator.equipment.weapons.verdict.mechanics import expire_verdict
from gi_simulator.equipment.weapons.verdict.models import VerdictState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.navia import actions as navia

NAVIA = 10000091
ZHONGLI = 10000030
SOURCE = 'weapon:verdict'


def request(refinement=1, seals=0):
    r = ActionRequest(action=navia.cast_skill(), party=[
        PartyMember(character=load_character('navia'), weapon=load_weapon('verdict', refinement=refinement)),
        PartyMember(character=load_character('zhongli'))])
    if seals:
        r.equipment_states[NAVIA] = EquipmentState(effects={SOURCE: VerdictState(seals=seals)})
    return r


def state(r):
    return r.equipment_states.get(NAVIA, EquipmentState()).effect(SOURCE)


def events(r, *items):
    return apply_action_result(r, record_combat_events(r, list(items)))


def shard():
    return ShieldEvent(source_id=ZHONGLI, target_id=ZHONGLI, absorption=1, duration=15, shield_type='crystallize',
                       element='hydro')


def lunar():
    return ReactionEvent(source_id=ZHONGLI, reaction=Reaction.LUNAR_CRYSTALLIZE, elements=['hydro', 'geo'])


def cast(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def seal_bonus(damage):
    return sum(u.values.get('damage_bonus', 0) for u in damage.buff_usages if '约印' in u.name)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.key == 'verdict' and registration.identity == 12512
    for refinement in range(1, 6):
        load_weapon('verdict', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_attack_and_skill_bonus_per_seal(refinement):
    attack = [b for b in collect_member_buffs(request(refinement), 0) if b.name == '裁断']
    assert attack[0].attack_percent == pytest.approx((15 + 5 * refinement) / 100)
    _, result = cast(request(refinement, seals=2), navia.cast_skill())
    assert seal_bonus(result.damages[0]) == pytest.approx(2 * (13.5 + 4.5 * refinement) / 100)


def test_seals_from_any_crystallize_shard_and_cap():
    r = events(request(), ShieldEvent(source_id=ZHONGLI, target_id=ZHONGLI, absorption=1, duration=20))
    assert state(r).seals == 0  # 角色自身的护盾不算晶片
    r = events(r, shard())
    assert state(r).seals == 1
    result = record_combat_events(r, [shard(), shard()])
    assert [(e.key, e.duration) for e in result.state_events] == [('verdict.seals', 15)] * 2
    assert state(apply_action_result(r, result)).seals == 2


def test_lunar_crystallize_gains_once_per_second():
    r = events(request(), lunar(), lunar())
    assert state(r).seals == 1 and not state(r).lunar_ready
    r = events(expire_verdict(r, 'navia', 'lunar'), lunar())
    assert state(r).seals == 2


def test_skill_hit_opens_clear_window_and_other_hits_ignore_seals():
    r, normal = cast(request(seals=2), navia.cast_normal(1))
    assert seal_bonus(normal.damages[0]) == 0 and state(r).seals == 2 and not state(r).clearing
    r, skill = cast(r, navia.cast_skill())
    assert seal_bonus(skill.damages[0]) > 0
    assert state(r).clearing and ('verdict.clear', 0.2) in [(e.key, e.duration) for e in skill.state_events]
    # 移除窗口内的元素战技仍享受增伤、不重复开窗。
    r, again = cast(r, navia.cast_skill())
    assert seal_bonus(again.damages[0]) > 0 and 'verdict.clear' not in [e.key for e in again.state_events]
    cleared = expire_verdict(r, 'navia', 'clear')
    assert state(cleared).seals == 0 and not state(cleared).clearing
    _, after = cast(cleared, navia.cast_skill())
    assert seal_bonus(after.damages[0]) == 0
    with pytest.raises(ValueError, match='holder'):
        expire_verdict(r, 'zhongli', 'clear')


def test_skill_without_seals_does_not_open_window():
    r, result = cast(request(), navia.cast_skill())
    assert not state(r).clearing and 'verdict.clear' not in [e.key for e in result.state_events]


def battle(steps, seals=0):
    states = {NAVIA: EquipmentState(effects={SOURCE: VerdictState(seals=seals)})} if seals else {}
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('navia'), weapon=load_weapon('verdict')),
               PartyMember(character=load_character('zhongli'))],
        equipment_states=states, rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected'))


def expiries(result):
    return [(e.frame, e.details['key']) for e in result.logs if e.kind == 'state_expire'
            and e.details['key'].startswith('verdict')]


def test_battle_skill_clears_seals_after_12_frames():
    result = battle([ActionCommand(action='skill'), Wait(frames=60)], seals=2)
    assert result.completed, result.error
    hit = next(log.frame for log in result.logs if log.kind == 'damage' and log.details['action'] == 'skill')
    assert expiries(result) == [(hit + 12, 'verdict.clear')]
    assert result.final_state['equipment'][str(NAVIA)]['effects'][SOURCE]['seals'] == 0


def hydro():
    return ActionCommand(actor='navia', action=Skill(name='hydro', element='hydro', multiplier=0),
                         timing=ActionTiming(duration_frames=0, hit_frames=[0], aura_units=1, icd_frames=0))


def test_battle_shard_pickup_grants_seal_for_15_seconds():
    result = battle([hydro(), ActionCommand(action='skill'), Wait(frames=60), PickUpCrystallize(), Wait(frames=1000)])
    assert result.completed, result.error
    (pick,) = [x['frame'] for x in result.reaction_outputs if x['kind'] == 'crystallize_pickup']
    # 战技命中时尚无约印，不开启移除窗口；拾取晶片获得的约印 15 秒后到期。
    assert expiries(result) == [(pick + 900, 'verdict.seals')]
