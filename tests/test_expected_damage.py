"""Expected-damage mode books each hit's expectation while keeping the sampled state path."""
from pathlib import Path

import pytest

from gi_simulator import Reaction as R, ReactionContributor, ReactionDamageRequest, ReactionModifier, \
    calculate_reaction_damage, simulate_battle
from gi_simulator.battle.config import _compile, _read_run
from gi_simulator.engine.reactions import expected_reaction_attribution

A, B = 10000089, 10000112
RUN = Path(__file__).resolve().parents[1] / 'examples' / 'battle.run.json'


def ranked_request(crit_rate=.5):
    return ReactionDamageRequest(reaction=R.LUNAR_CHARGED, element='electro', coefficient=0, contributors=[
        ReactionContributor(source_id=A, crit_rate=crit_rate, crit_damage=1, resistance=0,
                            modifiers=[ReactionModifier(additive_base_damage=100)]),
        ReactionContributor(source_id=B, crit_rate=crit_rate, crit_damage=1, resistance=0,
                            modifiers=[ReactionModifier(additive_base_damage=110)]),
    ])


def test_expected_attribution_of_ranked_contributors():
    # Outcomes (A crit?, B crit?) are equally likely; weights .6/.3 go to the realized ranking:
    # FF: B66 A30 | TF: A120 B33 | FT: B132 A30 | TT: B132 A60.
    result = calculate_reaction_damage(ranked_request())
    shares = expected_reaction_attribution(result)
    assert shares == pytest.approx({A: 60, B: 90.75})
    assert sum(shares.values()) == pytest.approx(result.expected)


@pytest.mark.parametrize('crit_rate, expected', [(0, {A: 30, B: 66}), (1, {A: 60, B: 132})])
def test_expected_attribution_degenerates_to_fixed_outcomes(crit_rate, expected):
    assert expected_reaction_attribution(calculate_reaction_damage(ranked_request(crit_rate))) == pytest.approx(expected)


def _example(mode):
    request = _compile(_read_run(RUN)).model_copy(update={'damage_mode': mode})
    result = simulate_battle(request)
    assert result.completed, result.error
    return result


@pytest.fixture(scope='module')
def runs():
    return {mode: _example(mode) for mode in ('sampled', 'expected')}


def _damage(result):
    return [entry for entry in result.logs if entry.kind == 'damage']


def test_expected_mode_books_the_sum_of_hit_expectations(runs):
    expected = runs['expected']
    entries = _damage(expected)
    assert entries and expected.damage_mode == 'expected'
    assert all(e.details['amount'] == e.details['expected'] and e.details['damage_mode'] == 'expected'
               for e in entries)
    assert expected.total_damage == pytest.approx(sum(e.details['expected'] for e in entries))
    assert sum(expected.damage_by_character.values()) == pytest.approx(expected.total_damage)
    assert sum(expected.damage_by_skill.values()) == pytest.approx(expected.total_damage)
    for entry in entries:
        assert sum(entry.details['attribution'].values()) == pytest.approx(entry.details['amount'])


def test_expected_mode_keeps_the_sampled_state_path(runs):
    sampled, expected = runs['sampled'], runs['expected']
    key = lambda result: [(e.frame, e.actor, e.details['skill'], e.details['critical'], e.details['expected'])
                          for e in _damage(result)]
    # Same RNG draws: identical hits, crit flags (for crit-triggered effects) and per-hit expectations.
    assert key(sampled) == key(expected)
    assert sampled.final_state == expected.final_state
    assert sampled.duration_frames == expected.duration_frames
    assert sampled.total_damage == pytest.approx(sum(e.details['amount'] for e in _damage(sampled)))
    assert 'damage_mode' not in _damage(sampled)[0].details


def test_sampled_remains_the_default():
    from gi_simulator import BattleRequest, Rotation, Wait
    from gi_simulator.models.battle_config import RunConfig
    assert BattleRequest.model_fields['damage_mode'].default == 'sampled'
    assert RunConfig.model_fields['damage_mode'].default == 'sampled'
    assert simulate_battle(BattleRequest(party=[dict(character='skirk')], rotations=[Rotation(steps=[Wait(frames=1)])])
                           ).damage_mode == 'sampled'


def test_attack_text_labels_expected_values(runs):
    text = runs['expected'].format_attacks()
    assert '期望值' in text and '未暴击' not in text
    assert '期望值' not in runs['sampled'].format_attacks()
