"""翠绿之影：描述校验、二件套风伤、四件套扩散/星扩散反应加成、按元素减抗、在场条件与按帧战斗。"""
from pathlib import Path

import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Swap,
                          Wait, apply_action_result, artifacts_from_stats, load_character, record_combat_events,
                          simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.artifacts.viridescent.definition import MECHANISMS
from gi_simulator.equipment.artifacts.viridescent.validation import validate_record
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.kazuha import actions as kazuha

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
MAIN = dict(sands='elemental_mastery', goblet='elemental_mastery', circlet='elemental_mastery')
KAZUHA = 10000047


def build(pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={'viridescentvenerer': pieces} if pieces else {})


def request(pieces=4, active=0):
    return ActionRequest(action=kazuha.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('kaedeharakazuha'), artifacts=build(pieces)),
        PartyMember(character=load_character('xingqiu'))])


def shreds(result):
    return [e for e in result.applied_effects if e.effect_id.startswith('viridescent.')]


def test_registration_record_and_mechanisms():
    assert equipment_registration('artifact:viridescentvenerer').identity == 15002
    validate_record(read_json('ChineseSimplified/artifacts/viridescentvenerer.json', FIXTURES))
    with pytest.raises(ValueError):
        validate_record({'effect2Pc': '获得15%风元素伤害加成。', 'effect4Pc': 'changed'})
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('pieces', [0, 2, 4])
def test_two_piece_anemo_and_four_piece_reaction_modifiers(pieces):
    buffs = collect_member_buffs(request(pieces), 0)
    anemo = sum(b.elemental_damage_bonus.get(Element.ANEMO, 0) for b in buffs if b.name.startswith('viridescent'))
    assert anemo == pytest.approx(.15 if pieces >= 2 else 0)
    modifiers = {m.name: m for b in buffs for m in b.reaction_modifiers}
    if pieces < 4:
        assert '翠绿之影·扩散' not in modifiers
        return
    assert modifiers['翠绿之影·扩散'].reactions == {Reaction.SWIRL}
    assert modifiers['翠绿之影·扩散'].damage_bonus == pytest.approx(.6)
    assert modifiers['翠绿之影·星扩散'].damage_bonus == pytest.approx(.2)


@pytest.mark.parametrize('reaction,elements,shredded', [
    ('swirl', ['anemo', 'hydro'], 'hydro'), ('swirl', ['anemo', 'pyro'], 'pyro'),
    ('stellar_swirl', ['anemo', 'cryo'], 'cryo')])
def test_shred_by_swirled_element(reaction, elements, shredded):
    result = record_combat_events(request(), [ReactionEvent(source_id=KAZUHA, reaction=reaction, elements=elements)])
    effect, = shreds(result)
    assert effect.target == 'enemy' and effect.duration == 10
    assert effect.buff.elemental_resistance_shred == {Element[shredded.upper()]: pytest.approx(.4)}


def test_no_shred_off_field_other_source_or_two_pieces():
    event = ReactionEvent(source_id=KAZUHA, reaction='swirl', elements=['anemo', 'hydro'])
    assert not shreds(record_combat_events(request(active=1), [event]))
    assert not shreds(record_combat_events(request(), [ReactionEvent(source_id='xingqiu', reaction='swirl',
                                                                       elements=['anemo', 'hydro'])]))
    assert not shreds(record_combat_events(request(2), [event]))


def test_same_element_shred_does_not_stack_across_holders():
    party = ActionRequest(action=kazuha.cast_skill(), party=[
        PartyMember(character=load_character('kaedeharakazuha'), artifacts=build(4)),
        PartyMember(character=load_character('xingqiu'))])
    event = ReactionEvent(source_id=KAZUHA, reaction='swirl', elements=['anemo', 'hydro'])
    r = apply_action_result(party, record_combat_events(party, [event]))
    r = apply_action_result(r, record_combat_events(r, [event]))
    from gi_simulator.engine.effects import active_buffs
    hydro = [b for b in active_buffs(r.enemy_buffs) if b.name.startswith('翠绿之影')]
    assert len(hydro) == 1


def battle(pieces):
    r = BattleRequest(party=[PartyMember(character=load_character('kaedeharakazuha'), artifacts=build(pieces)),
                             PartyMember(character=load_character('xingqiu'))],
                      rotations=[Rotation(steps=[Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                                 Swap(actor='kaedeharakazuha'), ActionCommand(action='skill'),
                                                 Wait(frames=30)])], log_mode='full')
    return simulate_battle(r)


def test_battle_swirl_bonus_and_shred():
    with_set, without = battle(4), battle(2)
    assert with_set.completed and without.completed
    swirl = lambda out: [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == 'swirl']
    assert swirl(with_set) and len(swirl(with_set)) == len(swirl(without))
    usages = {u['name'] for e in swirl(with_set) for u in e.details['buff_usages']}
    assert '翠绿之影·扩散' in usages or '翠绿之影·扩散反应' in usages
    assert swirl(with_set)[0].details['amount'] > swirl(without)[0].details['amount'] * 1.2
    applied = [e for e in with_set.logs if e.kind == 'buff' and e.details['effect'] == 'viridescent.hydro']
    assert applied and applied[0].details['duration'] == 10
