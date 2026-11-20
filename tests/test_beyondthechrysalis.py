"""蝶变：精炼参数、三种效果的顺序、战技与爆发施放、能量限频、星扩散修正、退场重置与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.runtime import _member_context
from gi_simulator.equipment.weapons.beyond_the_chrysalis.definition import MECHANISMS
from gi_simulator.equipment.weapons.beyond_the_chrysalis.mechanics import expire_chrysalis, stellar_swirl_modifiers
from gi_simulator.equipment.weapons.beyond_the_chrysalis.models import BeyondTheChrysalisState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.vesna import actions as vesna
from gi_simulator.skills.vesna.models import VesnaState

VESNA = 10000143
SOURCE = 'weapon:beyondthechrysalis'


def request(refinement=1, **state):
    r = ActionRequest(action=vesna.cast_skill(), party=[
        PartyMember(character=load_character('vesna'), weapon=load_weapon('beyondthechrysalis', refinement=refinement)),
        PartyMember(character=load_character('shenhe'))])
    r.character_states[VESNA] = VesnaState(**state)
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(VESNA, EquipmentState()).effect(SOURCE)


def devotion(r):
    return next((b for b in collect_member_buffs(r, 0) if b.name.endswith('忠忱之风')), None)


def modifiers(r):
    damage = ReactionDamageRequest(reaction=Reaction.STELLAR_SWIRL, element='cryo', origin='indirect',
                                   contributors=[ReactionContributor(source_id=VESNA)])
    return stellar_swirl_modifiers(_member_context(r, 0), r, damage)


def test_registration_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 11522
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r, _ = step(request(refinement), vesna.cast_skill())
    assert devotion(r).crit_damage == pytest.approx((40 + 16 * refinement) / 100)
    r, _ = step(r, vesna.cast_skill())  # 巡风列装中的翔风剑同样是元素战技施放
    (modifier,) = modifiers(r)[VESNA]
    assert modifier.damage_bonus == pytest.approx((27 + 9 * refinement) / 100)
    r, result = step(r, vesna.cast_burst())
    assert [e.amount for e in result.energy_events if e.reason == '蝶变·丰获之风'] == [4.5 + .5 * refinement]


def test_sequence_cycles_and_energy_interval():
    r, _ = step(request(), vesna.cast_skill())
    assert state(r).devotion and state(r).next_effect == 1
    r, _ = step(r, vesna.cast_burst())
    assert state(r).defiance and state(r).next_effect == 2
    r, first = step(r, vesna.cast_windborne())
    assert not state(r).energy_ready and len(first.energy_events) == 1
    r, _ = step(r, vesna.cast_windborne())
    r, _ = step(r, vesna.cast_burst())
    assert state(r).next_effect == 2
    r, again = step(r, vesna.cast_windborne())
    assert not [e for e in again.energy_events if e.reason == '蝶变·丰获之风'] and state(r).next_effect == 0
    r = expire_chrysalis(r, 'vesna', 'energy')
    assert state(r).energy_ready


def test_normal_attacks_do_not_advance():
    r, _ = step(request(), vesna.cast_normal_attack(1))
    assert state(r) == BeyondTheChrysalisState()


def test_expiry_and_conditions():
    r, _ = step(request(), vesna.cast_skill())
    assert devotion(expire_chrysalis(r, 'vesna', 'devotion')) is None
    assert not modifiers(r)
    r, _ = step(r, vesna.cast_burst())
    assert not modifiers(expire_chrysalis(r, 'vesna', 'defiance'))
    damage = ReactionDamageRequest(reaction=Reaction.SWIRL, element='cryo', origin='indirect',
                                   contributors=[ReactionContributor(source_id=VESNA)])
    assert not stellar_swirl_modifiers(_member_context(r, 0), r, damage)
    with pytest.raises(ValueError):
        expire_chrysalis(r, 'shenhe', 'devotion')


def test_battle_swap_resets_sequence():
    def run(steps):
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('vesna'), weapon=load_weapon('beyondthechrysalis')),
                   PartyMember(character=load_character('shenhe'))],
            rotations=[Rotation(steps=steps)], log_mode='full'))
        assert out.completed, out.error
        return out.final_state['equipment'][str(VESNA)]['effects'][SOURCE]
    final = run([ActionCommand(action='skill'), ActionCommand(action='skill'), Wait(frames=10)])
    assert final['next_effect'] == 2 and final['devotion'] and final['defiance']
    final = run([ActionCommand(action='skill'), ActionCommand(action='skill'), Swap(actor='shenhe'), Wait(frames=10)])
    assert final == BeyondTheChrysalisState().model_dump()
    final = run([ActionCommand(action='skill'), Wait(frames=11 * 60)])
    assert not final['devotion']


@pytest.mark.parametrize('character,key,kind', [('vesna', 'skill', 'skill'), ('vesna', 'windborne', 'skill'),
                                                ('vesna', 'transpose', 'skill'), ('varka', 'four_winds', 'skill'),
                                                ('varka', 'azure_devour', None), ('odette', 'skill_recast', 'skill'),
                                                ('vesna', 'burst', 'burst'), ('vesna', 'normal_attack_1', None),
                                                ('xingqiu', 'skill_hold', 'skill')])
def test_cast_kind_uses_registered_skill_casts(character, key, kind):
    from gi_simulator.equipment.common import cast_kind
    from gi_simulator.models import SkillAction
    member = load_character(character)
    r = ActionRequest(action=SkillAction(character_key=character, character_id=member.id, key=key),
                      party=[PartyMember(character=member)])
    assert cast_kind(r) == kind
