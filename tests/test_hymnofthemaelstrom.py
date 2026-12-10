"""漩流颂歌：精炼参数、治疗叠层、基于生命值上限的攻击力、冻结/星扩散强化、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, Buff, PartyMember, ReactionEvent, Rotation,
                          Swap, Wait, apply_action_result, calculate_action, load_character, load_weapon,
                          record_combat_events, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs, resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.hymn_of_the_maelstrom.definition import MECHANISMS
from gi_simulator.equipment.weapons.hymn_of_the_maelstrom.mechanics import expire_hymn
from gi_simulator.equipment.weapons.hymn_of_the_maelstrom.models import HymnOfTheMaelstromState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.vodyanitsa import actions as vody

VODYANITSA = 10000140
SOURCE = 'weapon:hymnofthemaelstrom'


def request(refinement=1, *, hp=None, active=0):
    r = ActionRequest(action=vody.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('vodyanitsa'), weapon=load_weapon('hymnofthemaelstrom', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])
    if hp is not None:
        r.party[0].buffs.append(Buff(name='test HP', flat_hp=hp - resolve_member_stats(r, 0)['hp']))
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def heal(r, times=1):
    r, _ = step(r, vody.cast_skill())
    result = None
    for _ in range(times):
        r, result = step(r, vody.cast_healing_tick())
    return r, result


def state(r):
    return r.equipment_states.get(VODYANITSA, EquipmentState()).effect(SOURCE)


def named(r, index, name):
    return next((b for b in collect_member_buffs(r, index) if b.name == name), None)


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:hymnofthemaelstrom').identity == 14524
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r = request(refinement, hp=50000)
    assert named(r, 0, '漩流颂歌').healing_bonus == pytest.approx((3 + refinement) / 100)
    r, _ = heal(r)
    assert named(r, 0, '告真的蜜酿·生命值上限').hp_percent == pytest.approx((3 + refinement) / 100)


def test_healing_stacks_and_refresh():
    r, result = heal(request(), 4)
    assert state(r).stacks == 3
    assert ('hymn.stacks', 10) in {(e.key, e.duration) for e in result.state_events}
    assert not state(expire_hymn(r, 'vodyanitsa', 'stacks')).stacks
    r, result = step(request(), vody.cast_skill())
    assert state(r).stacks == 0  # 战技本身不治疗


def test_attack_from_max_hp_over_threshold():
    r, _ = heal(request(hp=46000), 2)
    hp = resolve_member_stats(r, 0)['hp']
    attack = named(r, 0, '告真的蜜酿·攻击力')
    assert attack.attack_percent == pytest.approx(min(8, (hp - 40000) / 1000 * .4) * 2 / 100)
    r, _ = heal(request(hp=80000), 3)
    assert named(r, 0, '告真的蜜酿·攻击力').attack_percent == pytest.approx(.24)
    low, _ = heal(request(hp=30000))
    assert named(low, 0, '告真的蜜酿·攻击力') is None


def test_attack_only_for_active_member():
    r, _ = heal(request(hp=60000))
    off = r.model_copy(deep=True, update={'active_index': 1})
    assert named(off, 1, '告真的蜜酿·攻击力') is not None
    assert named(off, 0, '告真的蜜酿·攻击力') is None


@pytest.mark.parametrize('reaction,elements', [('freeze', ['hydro', 'cryo']), ('stellar_swirl', ['anemo', 'cryo'])])
def test_boost_after_freeze_or_stellar_swirl(reaction, elements):
    r, _ = heal(request(hp=46000))
    hp_before = named(r, 0, '告真的蜜酿·生命值上限').hp_percent
    result = record_combat_events(r, [ReactionEvent(source_id='xingqiu', reaction=reaction, elements=elements)])
    r = apply_action_result(r, result)
    assert state(r).boosted
    assert named(r, 0, '告真的蜜酿·生命值上限').hp_percent == pytest.approx(hp_before * 1.75)
    hp = resolve_member_stats(r, 0)['hp']
    assert named(r, 0, '告真的蜜酿·攻击力').attack_percent == pytest.approx(
        min(8, (hp - 40000) / 1000 * .4) * 1.75 / 100)
    assert not state(expire_hymn(r, 'vodyanitsa', 'boost')).boosted


def test_other_reactions_do_not_boost():
    r = request()
    result = record_combat_events(r, [ReactionEvent(source_id='xingqiu', reaction='swirl', elements=['anemo', 'hydro'])])
    assert not state(apply_action_result(r, result)).boosted


def test_state_and_expiry_validation():
    with pytest.raises(ValueError):
        HymnOfTheMaelstromState(stacks=4)
    with pytest.raises(ValueError):
        expire_hymn(request(), 'xingqiu', 'stacks')


def test_battle_off_field_healing_stacks():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('vodyanitsa'), weapon=load_weapon('hymnofthemaelstrom')),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=360)])],
        log_mode='full'))
    assert out.completed, out.error
    final = out.final_state['equipment'][str(VODYANITSA)]['effects'][SOURCE]
    assert final['stacks'] >= 1
