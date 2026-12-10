"""山王长牙：精炼参数、元素战技命中获取（在场、0.5 秒一次）、燃烧开始 / 烈绽放获取（2 秒一次）、6 层独立计时与上限、
元素战技 / 元素爆发增伤、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, Swap, ActionRequest, ActionTiming, BattleRequest, PartyMember, Rotation, Skill, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.fangofthemountainking.definition import MECHANISMS
from gi_simulator.equipment.weapons.fangofthemountainking.mechanics import expire_fang
from gi_simulator.equipment.weapons.fangofthemountainking.models import FangOfTheMountainKingState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.kinich import actions as kinich
from gi_simulator.skills.kinich.models import KinichState

KINICH = 10000101
BENNETT = 10000032
SOURCE = 'weapon:fangofthemountainking'


def request(refinement=1, stacks=0):
    r = ActionRequest(action=kinich.cast_loop_shot(), party=[
        PartyMember(character=load_character('kinich'), weapon=load_weapon('fangofthemountainking', refinement=refinement)),
        PartyMember(character=load_character('bennett'))])
    r.character_states[KINICH] = KinichState(blessing=True, nightsoul=20)
    if stacks:
        r.equipment_states[KINICH] = EquipmentState(effects={SOURCE: FangOfTheMountainKingState(
            slots=[i < stacks for i in range(6)], next_slot=stacks % 6)})
    return r


def state(r):
    return r.equipment_states.get(KINICH, EquipmentState()).effect(SOURCE)


def cast(r, action, active=0):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': active, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def events(r, *items):
    return apply_action_result(r, record_combat_events(r, list(items)))


def burning(ongoing=False):
    return ReactionEvent(source_id=BENNETT, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=ongoing)


def burgeon():
    return ReactionEvent(source_id=BENNETT, reaction=Reaction.BURGEON, elements=['hydro', 'dendro', 'pyro'])


def bonus(damage):
    return sum(u.values.get('damage_bonus', 0) for u in damage.buff_usages if '悬木祝赐' in u.name)


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.key == 'fangofthemountainking' and registration.identity == 12513
    for refinement in range(1, 6):
        load_weapon('fangofthemountainking', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_bonus_per_stack_on_skill_and_burst(refinement):
    per = (10 + 2.5 * (refinement - 1)) / 100
    _, shot = cast(request(refinement, stacks=6), kinich.cast_loop_shot())
    assert bonus(shot.damages[0]) == pytest.approx(6 * per)
    _, burst = cast(request(refinement, stacks=2), kinich.cast_burst())
    assert bonus(burst.damages[0]) == pytest.approx(2 * per)
    _, normal = cast(request(refinement, stacks=6), kinich.cast_normal(1))
    assert bonus(normal.damages[0]) == 0


def test_skill_hit_gains_one_stack_every_half_second_while_on_field():
    r, first = cast(request(), kinich.cast_loop_shot())
    # 获得层数的这次命中本身不享受加成（gcsim 在伤害后获取）。
    assert bonus(first.damages[0]) == 0 and sum(state(r).slots) == 1 and not state(r).skill_ready
    assert sorted((e.key, e.duration) for e in first.state_events) == [
        ('fangofthemountainking.skill', 0.5), ('fangofthemountainking.stack0', 6)]
    r, second = cast(r, kinich.cast_loop_shot())
    assert sum(state(r).slots) == 1 and bonus(second.damages[0]) == pytest.approx(.1)
    r, _ = cast(expire_fang(r, 'kinich', 'skill'), kinich.cast_loop_shot())
    assert sum(state(r).slots) == 2
    # 装备者不在场时不获取。
    off, _ = cast(request(), kinich.cast_loop_shot(), active=1)
    assert sum(state(off).slots) == 0


def test_burning_start_and_burgeon_grant_three_stacks_every_two_seconds():
    r = events(request(), burning(ongoing=True))
    assert sum(state(r).slots) == 0  # 燃烧进行中的再次反应不算触发燃烧
    r = events(r, burning(), burgeon())
    assert sum(state(r).slots) == 3 and not state(r).reaction_ready
    r = events(expire_fang(r, 'kinich', 'reaction'), burgeon())
    assert sum(state(r).slots) == 6


def test_six_independent_stacks_replace_the_oldest():
    r = events(request(stacks=5), burning())
    s = state(r)
    assert s.slots == [True] * 6 and s.next_slot == 2
    r = expire_fang(r, 'kinich', 'stack0')
    assert sum(state(r).slots) == 5
    with pytest.raises(ValueError, match='holder'):
        expire_fang(r, 'bennett', 'stack1')


def hit(element):
    return ActionCommand(actor='bennett', action=Skill(name=element, element=element, multiplier=0),
                         timing=ActionTiming(duration_frames=30, hit_frames=[0], aura_units=1, icd_frames=0))


def battle(steps):
    return simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('kinich'), weapon=load_weapon('fangofthemountainking')),
               PartyMember(character=load_character('bennett'))],
        rotations=[Rotation(steps=steps)], log_mode='full', damage_mode='expected'))


def gains(result):
    return [(e.frame, e.details['key']) for e in result.logs if e.kind == 'state_event'
            and e.details.get('key', '').startswith('fangofthemountainking.stack')]


def expiries(result):
    return [(e.frame, e.details['key']) for e in result.logs if e.kind == 'state_expire'
            and e.details['key'].startswith('fangofthemountainking.stack')]


def test_battle_burning_grants_three_stacks_once_per_burning():
    result = battle([Swap(actor='bennett'), hit('dendro'), hit('pyro'), hit('pyro'), Wait(frames=500)])
    assert result.completed, result.error
    reactions = [log.frame for log in result.logs if log.kind == 'reaction' and log.details['reaction'] == 'burning']
    assert len(reactions) > 2
    # 燃烧开始时获得 3 层；之后燃烧进行中的反应（含燃烧自身附着）不再获取，6 秒后同时到期。
    assert expiries(result) == [(reactions[0] + 360, f'fangofthemountainking.stack{i}') for i in range(3)]


def test_battle_skill_hits_stack_and_expire_independently():
    result = battle([ActionCommand(action='skill'), *[ActionCommand(action='normal') for _ in range(4)],
                     Wait(frames=500)])
    assert result.completed, result.error
    frames = [frame for frame, _ in expiries(result)]
    assert frames and frames == sorted(frames)
    assert all(b - a >= 30 for a, b in zip(frames, frames[1:]))
