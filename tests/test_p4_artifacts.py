"""穹境示现之夜、纺月的夜歌、晨星与月的晓歌：描述校验、件数门槛、月辉明光、后台月曜增伤与按帧战斗。"""
from pathlib import Path

import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character,
                          record_combat_events, simulate_battle)
from gi_simulator.data.upstream import read_json
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.engine.reaction_runtime import prepare_reaction_damage
from gi_simulator.engine.effects import switch_active_member_in_place
from gi_simulator.equipment.artifacts.aubade_of_morningstar_and_moon.mechanics import expire_aubade
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.skills.ineffa import actions as ineffa

FIXTURES = Path(__file__).with_name('fixtures') / 'artifacts'
INEFFA, XINGQIU, FLINS = 10000116, 10000025, 10000120
MAIN = dict(sands='attack_percent', goblet='attack_percent', circlet='crit_rate')
SETS = {'nightoftheskysunveiling': 'night_of_the_skys_unveiling', 'silkenmoonsserenade': 'silken_moons_serenade',
        'aubadeofmorningstarandmoon': 'aubade_of_morningstar_and_moon'}


def build(key, pieces):
    return artifacts_from_stats(main_stats=MAIN, substats={}, sets={key: pieces} if pieces else {})


def request(key, pieces=4, *, partner='xingqiu', third=None):
    party = [PartyMember(character=load_character('ineffa'), artifacts=build(key, pieces)),
             PartyMember(character=load_character(partner))]
    if third:
        party.append(PartyMember(character=load_character(third)))
    return ActionRequest(action=ineffa.cast_skill(), party=party)


def lunar_event(source='xingqiu'):
    return ReactionEvent(source_id=source, reaction=Reaction.LUNAR_CHARGED, elements=['hydro', 'electro'])


def dispatch(r, *events):
    return apply_action_result(r, record_combat_events(r, list(events)))


def lunar_totals(r, field='damage_bonus'):
    from gi_simulator.engine.reaction_runtime import build_reaction_request
    damage = build_reaction_request(r, Reaction.LUNAR_CHARGED, 'electro', {INEFFA, XINGQIU})
    return {c.source_id: c.modifiers.get(field, 0) for c in prepare_reaction_damage(r, damage).result.contributions}


@pytest.mark.parametrize('key', SETS)
def test_registration_records_and_mechanisms(key):
    import importlib
    registration = equipment_registration(f'artifact:{key}')
    package = importlib.import_module(f'gi_simulator.equipment.artifacts.{SETS[key]}.validation')
    package.validate_record(read_json(f'ChineseSimplified/artifacts/{key}.json', FIXTURES))
    with pytest.raises(ValueError):
        package.validate_record({'effect2Pc': 'changed', 'effect4Pc': 'changed'})
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('key,field,value', [('nightoftheskysunveiling', 'elemental_mastery', 80),
                                             ('silkenmoonsserenade', 'energy_recharge', .2),
                                             ('aubadeofmorningstarandmoon', 'elemental_mastery', 80)])
def test_two_piece_static(key, field, value):
    assert resolve_member_stats(request(key, 2), 0)[field] - resolve_member_stats(request(key, 0), 0)[field] == \
        pytest.approx(value)


# ---- 穹境示现之夜 ---------------------------------------------------------------------------

@pytest.mark.parametrize('gleam,crit', [(False, .15), (True, .30)])
def test_night_intent_crit_and_party_bonus(gleam, crit):
    r = request('nightoftheskysunveiling', third='flins' if gleam else None)
    before = resolve_member_stats(r, 0)['crit_rate']
    r = dispatch(r, lunar_event())
    assert resolve_member_stats(r, 0)['crit_rate'] - before == pytest.approx(crit)
    assert lunar_totals(r)[XINGQIU] == pytest.approx(.1)


def test_night_requires_holder_on_field_and_four_pieces():
    off = request('nightoftheskysunveiling').model_copy(update={'active_index': 1})
    assert lunar_totals(dispatch(off, lunar_event()))[XINGQIU] == 0
    two = dispatch(request('nightoftheskysunveiling', 2), lunar_event())
    assert lunar_totals(two)[XINGQIU] == 0


# ---- 纺月的夜歌 ------------------------------------------------------------------------------

@pytest.mark.parametrize('gleam,mastery', [(False, 60), (True, 120)])
def test_silken_devotion_from_elemental_damage(gleam, mastery):
    r = request('silkenmoonsserenade', third='flins' if gleam else None)
    before = resolve_member_stats(r, 1)['elemental_mastery']
    r = r.model_copy(deep=True, update={'caster_index': 0, 'active_index': 0})
    r = apply_action_result(r, calculate_action(r))
    assert resolve_member_stats(r, 1)['elemental_mastery'] - before == pytest.approx(mastery)
    assert lunar_totals(r)[INEFFA] == pytest.approx(.1)


def test_gleaming_moon_types_add_up_but_same_type_does_not_stack():
    party = [PartyMember(character=load_character('ineffa'), artifacts=build('nightoftheskysunveiling', 4)),
             PartyMember(character=load_character('xingqiu'), artifacts=build('silkenmoonsserenade', 4)),
             PartyMember(character=load_character('flins'), artifacts=build('nightoftheskysunveiling', 4))]
    r = ActionRequest(action=ineffa.cast_skill(), party=party)
    r = dispatch(r, lunar_event())
    from gi_simulator.skills.xingqiu import actions as xq
    r = r.model_copy(deep=True, update={'action': xq.cast_skill(), 'caster_index': 1, 'active_index': 0})
    r = apply_action_result(r, calculate_action(r))
    # 蓄念（两名装备者不叠加）+ 崇信，各计一次。
    assert lunar_totals(r)[INEFFA] == pytest.approx(.2)


# ---- 晨星与月的晓歌 --------------------------------------------------------------------------

@pytest.mark.parametrize('gleam,bonus', [(False, .2), (True, .6)])
def test_aubade_off_field_bonus_and_grace(gleam, bonus):
    r = request('aubadeofmorningstarandmoon', third='flins' if gleam else None)
    assert lunar_totals(r)[INEFFA] == 0  # 在场且没有登场宽限
    off = r.model_copy(update={'active_index': 1})
    assert lunar_totals(off)[INEFFA] == pytest.approx(bonus) and lunar_totals(off)[XINGQIU] == 0
    back = off.model_copy(deep=True)
    switch_active_member_in_place(back, 0)
    assert lunar_totals(back)[INEFFA] == pytest.approx(bonus)
    assert lunar_totals(expire_aubade(back, 'ineffa'))[INEFFA] == 0


def test_battle_aubade_grace_ends_three_seconds_after_entering():
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('xingqiu')),
               PartyMember(character=load_character('ineffa'), artifacts=build('aubadeofmorningstarandmoon', 4))],
        rotations=[Rotation(steps=[Swap(actor='ineffa'), Wait(frames=300)])], log_mode='full'))
    assert battle.completed, battle.error
    swap = next(e.frame for e in battle.logs if e.kind == 'swap')
    expiry = [e.frame for e in battle.logs if e.kind == 'state_expire' and e.details['key'] == 'aubade.grace']
    assert expiry == [swap + 180]


def test_battle_night_intent_on_lunar_charged():
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('ineffa'), artifacts=build('nightoftheskysunveiling', 4)),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), ActionCommand(action='skill'),
                                   Swap(actor='ineffa'), ActionCommand(action='normal'), Wait(frames=200)])],
        log_mode='full'))
    assert battle.completed, battle.error
    back = [e.frame for e in battle.logs if e.kind == 'swap'][-1]
    crit = [e.frame for e in battle.logs if e.kind == 'buff' and e.details.get('effect') == 'nightoftheskysunveiling.crit']
    # 只在伊涅芙回到场上后触发。
    assert crit and min(crit) >= back
