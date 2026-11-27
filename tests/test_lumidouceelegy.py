"""柔灯挽歌：精炼参数、常驻攻击力、触发燃烧 / 对燃烧敌人造成草元素伤害叠层（无间隔、后台可触发）、两层回能（12 秒一次）、
命中时读取的增伤、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, ActionTiming, BattleRequest, PartyMember, Rotation, Skill, Swap,
                          Wait, apply_action_result, calculate_action, load_character, load_weapon,
                          record_combat_events, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.lumidouceelegy.definition import MECHANISMS
from gi_simulator.equipment.weapons.lumidouceelegy.mechanics import expire_in_place
from gi_simulator.equipment.weapons.lumidouceelegy.models import LumidouceElegyState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import HitContext
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.emilie import actions as emilie

EMILIE = 10000099
BENNETT = 10000032
SOURCE = 'weapon:lumidouceelegy'
BURNING = [HitContext(enemy_auras=['pyro', 'dendro', 'burning'])]


def request(refinement=1, stacks=0, energy_ready=True):
    r = ActionRequest(action=emilie.cast_skill(), party=[
        PartyMember(character=load_character('emilie'), weapon=load_weapon('lumidouceelegy', refinement=refinement)),
        PartyMember(character=load_character('bennett'))])
    r.equipment_states[EMILIE] = EquipmentState(effects={SOURCE: LumidouceElegyState(stacks=stacks,
                                                                                    energy_ready=energy_ready)})
    return r


def state(r):
    return r.equipment_states[EMILIE].effect(SOURCE)


def cast(r, action, contexts=None, active=0):
    update = {'action': action, 'caster_index': 0, 'active_index': active, 'hit': True}
    if contexts is not None:
        update['hit_contexts'] = contexts
    r = r.model_copy(deep=True, update=update)
    result = calculate_action(r)
    return apply_action_result(r, result), result


def events(r, *items):
    result = record_combat_events(r, list(items))
    return apply_action_result(r, result), result


def burning(source=EMILIE, ongoing=False):
    return ReactionEvent(source_id=source, reaction=Reaction.BURNING, elements=['pyro', 'dendro'], ongoing=ongoing)


def bonus(damage):
    return sum(u.values.get('damage_bonus', 0) for u in damage.buff_usages if u.name.startswith('柔灯挽歌·'))


def energy(result):
    return [e.amount for e in result.energy_events if e.reason == '柔灯挽歌']


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.key == 'lumidouceelegy' and registration.identity == 13513
    for refinement in range(1, 6):
        load_weapon('lumidouceelegy', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_attack_bonus_and_energy(refinement):
    attack = [b for b in collect_member_buffs(request(refinement), 0) if b.name == '柔灯挽歌']
    assert attack[0].attack_percent == pytest.approx((11 + 4 * refinement) / 100)
    _, skill = cast(request(refinement, stacks=2), emilie.cast_skill())
    assert bonus(skill.damages[0]) == pytest.approx(2 * (13 + 5 * refinement) / 100)
    _, result = events(request(refinement, stacks=1), burning())
    assert energy(result) == [11 + refinement]


def test_burning_trigger_only_from_equipper_and_only_when_burning_starts():
    r, _ = events(request(), burning(ongoing=True), burning(source=BENNETT))
    assert state(r).stacks == 0
    r, result = events(r, burning())
    assert state(r).stacks == 1 and not energy(result)
    assert [(e.key, e.duration) for e in result.state_events] == [('lumidouceelegy.stacks', 8)]


def test_dendro_damage_on_burning_target_stacks_after_the_hit():
    r, first = cast(request(), emilie.action('case_attack'), contexts=BURNING)
    # 获得层数的这次命中本身不享受增伤（gcsim：AttackMod 在伤害前读取）。
    assert bonus(first.damages[0]) == 0 and state(r).stacks == 1
    # 后台（柔灯之匣在艾梅莉埃不在场时）也能触发；无触发间隔，叠满两层时回能。
    r, second = cast(r, emilie.action('case_attack'), contexts=BURNING, active=1)
    assert bonus(second.damages[0]) == pytest.approx(.18) and state(r).stacks == 2
    assert energy(second) == [12] and not state(r).energy_ready
    # 两层刷新时仍在 12 秒限频内，不再回能。
    r, third = cast(r, emilie.action('case_attack'), contexts=BURNING)
    assert bonus(third.damages[0]) == pytest.approx(.36) and not energy(third)
    # 未燃烧的敌人不叠层。
    plain, _ = cast(request(), emilie.action('case_attack'), contexts=[HitContext(enemy_auras=['pyro'])])
    assert state(plain).stacks == 0


def test_refresh_at_two_stacks_restores_energy_after_interval():
    r, result = events(request(stacks=2), burning())
    assert energy(result) == [12]
    r = r.model_copy(deep=True)
    expire_in_place(state(r), 'lumidouceelegy.stacks')
    assert state(r).stacks == 0 and not state(r).energy_ready
    expire_in_place(state(r), 'lumidouceelegy.energy')
    assert state(r).energy_ready
    with pytest.raises(ValueError):
        expire_in_place(state(r), 'lumidouceelegy.other')


def hit(element):
    return ActionCommand(actor='bennett', action=Skill(name=element, element=element, multiplier=0),
                         timing=ActionTiming(duration_frames=30, hit_frames=[0], aura_units=1, icd_frames=0))


def test_battle_case_attacks_on_burning_target_stack_and_restore_energy():
    result = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('emilie'), weapon=load_weapon('lumidouceelegy')),
               PartyMember(character=load_character('bennett'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='bennett'), hit('pyro'), Wait(frames=900)])],
        log_mode='full', damage_mode='expected'))
    assert result.completed, result.error
    restores = [log for log in result.logs if log.kind == 'energy' and log.details.get('reason') == '柔灯挽歌']
    expiries = [log.frame for log in result.logs if log.kind == 'state_expire'
                and log.details['key'] == 'lumidouceelegy.energy']
    # 燃烧期间柔灯之匣的草元素攻击持续叠层，回能每 12 秒一次。
    assert len(restores) == 2 and expiries[0] == restores[0].frame + 720
    assert restores[1].frame - restores[0].frame >= 720
