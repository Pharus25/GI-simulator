import pytest

from gi_simulator import load_character, load_skill, load_skill_parameters
from gi_simulator.engine.stats import resolve_stats
from gi_simulator.data.upstream import (
    read_snapshot, character_properties, parse_go_arrays, parse_curves,
)


def test_level_one_and_ascension_boundary():
    fresh = load_character('escoffier', level=1, ascension=0)
    assert fresh.id == 10000112
    assert resolve_stats(fresh, {})['attack'] == pytest.approx(26.999)
    before = resolve_stats(load_character('escoffier', level=40, ascension=1), {})
    after = resolve_stats(load_character('escoffier', level=40, ascension=2), {})
    assert before['crit_rate'] == pytest.approx(0.05)
    assert after['crit_rate'] == pytest.approx(0.098)
    assert after['attack'] - before['attack'] == pytest.approx(39.594425 - 23.14751)


@pytest.mark.parametrize('level,ascension', [(0, 0), (101, 6), (90, 5), (19, 1), (90, 7), (90.5, 6)])
def test_invalid_character_progression(level, ascension):
    with pytest.raises(ValueError):
        load_character('escoffier', level=level, ascension=ascension)


def test_other_characters_and_traveler_form():
    assert load_character('10000002').name == '神里绫华'
    assert load_character('10000005-501').id == 10000005
    with pytest.raises(KeyError):
        load_character('does-not-exist')


def test_skill_levels_healing_and_multi_hit():
    assert load_skill('escoffier_normal_attack_1', level=1).multiplier == pytest.approx(0.51551)
    assert load_skill('escoffier_normal_attack_1', level=15).multiplier == pytest.approx(1.378689)
    assert load_skill('escoffier_skill_tick', level=10).multiplier == pytest.approx(2.16)
    assert load_skill('escoffier_burst', level=10).multiplier == pytest.approx(10.6704)
    params = load_skill_parameters('escoffier', level=10)
    assert params['attack'][2] == pytest.approx([0.652316, 0.797274])
    assert params['burstHealPer'] == pytest.approx(3.096576)
    assert params['burstHealFlat'] == pytest.approx(2372.936)


@pytest.mark.parametrize('level', [0, 16, 1.5, True])
def test_invalid_skill_level(level):
    with pytest.raises(ValueError):
        load_skill('escoffier_burst', level=level)
    with pytest.raises(ValueError):
        load_skill_parameters('escoffier', level=level)


def test_import_parser_handles_comments_and_rejects_code():
    assert parse_go_arrays('hit = [][]float64{{1, 2,}, {3, 4,},} // 99') == {'hit': [[1, 2], [3, 4]]}
    with pytest.raises(ValueError):
        parse_go_arrays('hit = []float64{execute(),}')
    with pytest.raises(ValueError):
        parse_go_arrays('hit = []float64{1,')
    with pytest.raises(ValueError):
        parse_curves('unexpected source format')


def test_snapshot_curve_coverage_and_provenance():
    snapshot = read_snapshot()
    assert len(snapshot['sources']) == 5
    assert all(len(item['sha256']) == 64 for item in snapshot['sources'])
    assert snapshot['character_curves']['10000112']['4'] == 'GROW_CURVE_ATTACK_S5'
    for key in snapshot['characters']:
        _, props = character_properties(snapshot, key, 90, 6)
        assert props['1'] > 0 and props['4'] > 0 and props['7'] > 0


def test_manual_skill_and_source_exclusivity(monkeypatch):
    from gi_simulator.data import loader
    record = loader._SkillConfig(name='Manual', multiplier=250, element='ice')
    monkeypatch.setattr(loader, '_load_record', lambda *args: record)
    assert load_skill('manual').multiplier == pytest.approx(2.5)
    with pytest.raises(ValueError):
        load_skill('manual', level=1)
    with pytest.raises(ValueError):
        loader._SkillConfig(name='Mixed', element='ice', multiplier=100,
                            source_parameter='escoffier.burst')
    with pytest.raises(ValueError):
        loader._CharacterConfig(id=1, name='Mixed', level=90, element='ice',
                                source_key='10000112', stats={'base_attack': 1})


def test_skill_array_validation():
    from gi_simulator.data.upstream import validate_skill_arrays
    validate_skill_arrays(read_snapshot()['skill_parameters']['escoffier'])
    for values in ([], [1] * 14, [float('nan')] * 15):
        with pytest.raises(ValueError):
            validate_skill_arrays({'burst': values})
