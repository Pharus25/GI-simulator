from gi_simulator.skills.escoffier.definition import DEFINITION
from gi_simulator.skills.escoffier import actions as escoffier
import pytest

from gi_simulator import load_character, load_skill_parameters
from gi_simulator.engine.stats import resolve_stats
from gi_simulator.data.upstream import (
    read_character_data, read_skill_parameters, character_properties,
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


def test_native_alias_and_enka_types():
    from enka.models.gi import Character
    from enka.enums.gi import Element
    assert isinstance(load_character('kamisatoayaka'), Character)
    assert load_character('kamisatoayaka').id == 10000002
    assert load_character('10000005-504').element == Element.ANEMO
    assert load_character('10000007-703').element == Element.HYDRO
    with pytest.raises(KeyError):
        load_character('10000005-999')


@pytest.mark.parametrize('key,expected', [('lauma', 315.2), ('nefer', 100)])
def test_missing_upstream_base_mastery_is_preserved(key, expected):
    assert resolve_stats(load_character(key), {})['elemental_mastery'] == pytest.approx(expected)


def test_native_genshindb_skill_mapping():
    raw = {combat: {f'param{i}': [i + offset] * 15 for i in range(1, 10)}
           for combat, offset in [('combat1', 0), ('combat2', 100), ('combat3', 200)]}
    mapped = DEFINITION.export_parameters(raw)
    assert mapped['normal_attack_3_hit_1'] == [3] * 15
    assert mapped['normal_attack_3_hit_2'] == [4] * 15
    assert mapped['skill_tick'] == [102] * 15
    assert mapped['burst_heal_percent'] == [202] * 15
    assert mapped['burst_heal_flat'] == [203] * 15
    del raw['combat3']['param3']
    with pytest.raises(KeyError):
        DEFINITION.export_parameters(raw)


def test_skill_levels_healing_and_multi_hit():
    assert escoffier.normal_attack_1(level=1).multiplier == pytest.approx(0.51551)
    assert escoffier.normal_attack_1(level=15).multiplier == pytest.approx(1.378689)
    assert escoffier.skill_tick(level=10).multiplier == pytest.approx(2.16)
    assert escoffier.burst(level=10).multiplier == pytest.approx(10.6704)
    params = load_skill_parameters('escoffier', level=10)
    assert params['normal_attack_3_hit_1'] == pytest.approx(0.652316)
    assert params['normal_attack_3_hit_2'] == pytest.approx(0.797274)
    assert params['burst_heal_percent'] == pytest.approx(3.096576)
    assert params['burst_heal_flat'] == pytest.approx(2372.936)


@pytest.mark.parametrize('level', [0, 16, 1.5, True])
def test_invalid_skill_level(level):
    with pytest.raises(ValueError):
        escoffier.burst(level=level)
    with pytest.raises(ValueError):
        load_skill_parameters('escoffier', level=level)


def test_snapshot_curve_coverage():
    snapshot = read_character_data()
    assert 'curve_types' not in snapshot and 'character_curves' not in snapshot
    assert snapshot['characters']['10000112']['curve']['attack'] == 'GROW_CURVE_ATTACK_S5'
    for key in snapshot['characters']:
        _, props = character_properties(snapshot, key, 90, 6)
        assert props['1'] > 0 and props['4'] > 0 and props['7'] > 0


def test_skill_array_validation():
    from gi_simulator.data.upstream import validate_skill_arrays
    validate_skill_arrays(read_skill_parameters('escoffier'))
    for values in ([], [1] * 14, [float('nan')] * 15, [[1] * 15]):
        with pytest.raises(ValueError):
            validate_skill_arrays({'burst': values})


@pytest.mark.parametrize('character', ['furina', 'skirk', 'vodyanitsa'])
def test_description_edits_do_not_block_numeric_validation(tmp_path, character):
    import json
    import shutil
    from pathlib import Path
    from gi_simulator.extensions.registry import characters, resolve

    shutil.copytree(Path(__file__).with_name('fixtures') / character, tmp_path, dirs_exist_ok=True)
    for kind, key in [('talents', 'combat2'), ('constellations', 'c1')]:
        path = tmp_path / f'ChineseSimplified/{kind}/{character}.json'
        record = json.loads(path.read_text(encoding='utf-8'))
        record[key]['description'] += '（说明文字修订）'
        path.write_text(json.dumps(record), encoding='utf-8')
    validate = resolve(characters()[character].validate_data)
    validate(tmp_path)
    path = tmp_path / 'stats/talents.json'
    record = json.loads(path.read_text(encoding='utf-8'))
    record[character]['combat2']['param1'] = []
    path.write_text(json.dumps(record), encoding='utf-8')
    from gi_simulator import clear_data_cache
    clear_data_cache()
    with pytest.raises(ValueError):
        validate(tmp_path)
