"""超越之匙：精炼参数、重击叠层与间隔、星反应修正、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.runtime import _member_context
from gi_simulator.equipment.weapons.teaspoon_of_transcendence.definition import MECHANISMS
from gi_simulator.equipment.weapons.teaspoon_of_transcendence.mechanics import expire_teaspoon, stellar_modifiers
from gi_simulator.equipment.weapons.teaspoon_of_transcendence.models import TeaspoonOfTranscendenceState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.varka import actions as varka

VARKA = 10000128
SOURCE = 'weapon:ateaspoonoftranscendence'


def request(refinement=1):
    return ActionRequest(action=varka.cast_charged_attack(), party=[
        PartyMember(character=load_character('varka'), weapon=load_weapon('ateaspoonoftranscendence', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def state(r):
    return r.equipment_states.get(VARKA, EquipmentState()).effect(SOURCE)


def modifiers(r, reaction=Reaction.STELLAR_SWIRL):
    origin = 'indirect' if reaction == Reaction.STELLAR_SWIRL else 'direct'
    damage = ReactionDamageRequest(reaction=reaction, element='cryo', origin=origin,
                                   contributors=[ReactionContributor(source_id=VARKA)])
    return stellar_modifiers(_member_context(r, 0), r, damage)


def charged(r):
    r, _ = step(r, varka.cast_charged_attack())
    return expire_teaspoon(r, 'varka', 'icd')


def test_registration_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 12516
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r = request(refinement)
    attack = next(b for b in collect_member_buffs(r, 0) if b.name == '超越之匙')
    assert attack.attack_percent == pytest.approx((21 + 7 * refinement) / 100)
    r = charged(charged(r))
    (modifier,) = modifiers(r)[VARKA]
    assert modifier.damage_bonus == pytest.approx(2 * (12 + 4 * refinement) / 100)
    assert modifier.reactions == {Reaction.STELLAR_CONDUCT, Reaction.STELLAR_SWIRL}
    assert modifiers(r, Reaction.STELLAR_CONDUCT)


def test_one_stack_per_interval_and_cap():
    r, _ = step(request(), varka.cast_charged_attack())
    assert state(r).stacks == 1 and not state(r).ready  # 两段同时命中只叠一层
    r, _ = step(r, varka.cast_charged_attack())
    assert state(r).stacks == 1
    r = charged(charged(charged(expire_teaspoon(r, 'varka', 'icd'))))
    assert state(r).stacks == 3
    assert not state(expire_teaspoon(r, 'varka', 'stacks')).stacks


def test_only_charged_hits_count():
    r, _ = step(request(), varka.cast_normal_attack(1))
    r, _ = step(r, varka.cast_skill())
    r, _ = step(request(), varka.cast_charged_attack(), hit=False)
    assert state(r) == TeaspoonOfTranscendenceState()
    assert not modifiers(request())


def test_battle_stacks_expire():
    def run(steps):
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('varka'), weapon=load_weapon('ateaspoonoftranscendence')),
                   PartyMember(character=load_character('xingqiu'))],
            rotations=[Rotation(steps=steps)], log_mode='full'))
        assert out.completed, out.error
        return out.final_state['equipment'][str(VARKA)]['effects'][SOURCE]
    assert run([ActionCommand(action='charged_attack')] * 3 + [Wait(frames=10)])['stacks'] == 3
    assert run([ActionCommand(action='charged_attack'), Wait(frames=5 * 60 + 10)])['stacks'] == 0
