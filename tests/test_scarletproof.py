"""血红之证：描述校验、二件套攻击力、四件套星扩散后的暴击率与星扩散增伤、到期与按帧战斗。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Swap,
                          Wait, apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          record_combat_events, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.scarlet_proof.definition import MECHANISMS
from gi_simulator.equipment.artifacts.scarlet_proof.mechanics import expire_scarlet_proof
from gi_simulator.equipment.artifacts.scarlet_proof.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.vesna import actions as vesna
from gi_simulator.skills.vesna.models import VesnaState

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
VESNA = 10000143
SOURCE = 'artifact:scarletproof'


def build(pieces):
    return artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='anemo_damage_bonus', circlet='crit_rate'),
                                substats={}, sets={'scarletproof': pieces} if pieces else {})


def request(pieces=4):
    return ActionRequest(action=vesna.cast_burst(), party=[
        PartyMember(character=load_character('vesna'), artifacts=build(pieces)),
        PartyMember(character=load_character('shenhe'))])


def react(r, source='vesna', reaction='stellar_swirl', elements=('anemo', 'cryo')):
    return apply_action_result(r, record_combat_events(r, [ReactionEvent(source_id=source, reaction=reaction,
                                                                         elements=list(elements))]))


def window(r):
    return next((b for b in collect_member_buffs(r, 0) if b.name == '血红之证·星扩散后'), None)


def test_registration_record_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 15047
    validate_record(read_json('ChineseSimplified/artifacts/scarletproof.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '攻击力提高18%。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_two_piece_attack():
    attack = [b for b in collect_member_buffs(request(2), 0) if b.attack_percent == pytest.approx(.18)]
    assert attack and not [b for b in collect_member_buffs(request(0), 0) if b.attack_percent == pytest.approx(.18)]


def test_four_piece_window():
    r = react(request())
    buff = window(r)
    assert buff.crit_rate == pytest.approx(.16)
    (modifier,) = buff.reaction_modifiers
    assert modifier.reactions == {Reaction.STELLAR_SWIRL} and modifier.damage_bonus == pytest.approx(.4)
    assert window(expire_scarlet_proof(r, 'vesna')) is None
    assert window(react(request(), reaction='swirl', elements=('anemo', 'hydro'))) is None
    assert window(react(request(), source='shenhe')) is None
    assert window(react(request(2))) is None


def test_stellar_swirl_damage_increases():
    def blade(r):
        r = r.model_copy(deep=True, update={'action': vesna.cast_burst()})
        r.character_states[VESNA] = VesnaState(radiance='stellar_swirl')
        return calculate_action(r).damages[0].non_critical
    assert blade(react(request())) > blade(request()) * 1.2


def test_battle_window_from_stellar_swirl():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('vesna'), artifacts=build(4)),
               PartyMember(character=load_character('shenhe'))],
        rotations=[Rotation(steps=[Swap(actor='shenhe'), ActionCommand(action='skill'), Swap(actor='vesna'),
                                   ActionCommand(action='skill'), Wait(frames=30)])], log_mode='full'))
    assert out.completed, out.error
    assert any(e.kind == 'damage' and e.details['reaction'] == 'stellar_swirl' for e in out.logs)
    assert out.final_state['equipment'][str(VESNA)]['effects'][SOURCE]['active']
