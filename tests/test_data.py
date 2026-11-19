import pytest
from pydantic import ValidationError

from enka.enums.gi import Element
from gi_simulator import Skill


def test_skill_model_validation_reports_invalid_multiplier():
    with pytest.raises(ValidationError):
        Skill(name="Invalid", multiplier=-1, element=Element.PYRO)


@pytest.mark.parametrize("values, expected", [
    ({}, (1.0, 0.0, 0.0)),
    ({"energy_recharge": 132, "healing_bonus": 22.2, "physical_damage_bonus": 30},
     (1.32, 0.222, 0.3)),
    ({"energy_recharge": 0}, (0.0, 0.0, 0.0)),
])
def test_character_extended_stats_load_and_resolve(monkeypatch, values, expected):
    from gi_simulator.data import loader
    from gi_simulator.engine.stats import resolve_stats

    props = {'23': values.get('energy_recharge', 100) / 100,
             '26': values.get('healing_bonus', 0) / 100,
             '30': values.get('physical_damage_bonus', 0) / 100}
    monkeypatch.setattr(loader, 'character_properties',
                        lambda *args: ({'id': 10000112, 'name': 'Test'}, props))
    stats = resolve_stats(loader.load_character('escoffier'), {})
    assert tuple(stats[key] for key in (
        "energy_recharge", "healing_bonus", "physical_damage_bonus"
    )) == pytest.approx(expected)


def test_bundled_character_contains_all_supported_stats():
    from gi_simulator import load_character
    from gi_simulator.data.loader import _STAT_TYPES
    from gi_simulator.engine.stats import resolve_stats

    character = load_character("escoffier")
    assert set(character.stats) == set(_STAT_TYPES.values())
    stats = resolve_stats(character, {})
    assert character.level == 90
    assert stats["attack"] == pytest.approx(346.81, abs=0.005)
    assert stats["hp"] == pytest.approx(13348.04, abs=0.005)
    assert stats["defense"] == pytest.approx(731.66, abs=0.005)
    assert stats["crit_rate"] == pytest.approx(0.242)


def test_character_name_validation_detects_renames(tmp_path):
    import json as _json
    import pytest as _pytest
    from gi_simulator.data.upstream import validate_character_names
    base = tmp_path / 'ChineseSimplified'
    for kind, record in (('talents', {'passive1': {'name': '停不了的圆舞', 'description': '众水的歌者'}}),
                         ('constellations', {'c1': {'name': '甲', 'description': ''}})):
        (base / kind).mkdir(parents=True)
        (base / kind / 'demo.json').write_text(_json.dumps(record, ensure_ascii=False), encoding='utf-8')
    validate_character_names('demo', tmp_path, talents={'passive1': '停不了的圆舞'},
                             constellations={'c1': '甲'}, terms={'众水的歌者': ('talents', 'passive1')})
    with _pytest.raises(ValueError, match='name changed'):
        validate_character_names('demo', tmp_path, talents={'passive1': '止不住的独舞'})
    with _pytest.raises(ValueError, match='no longer mentions'):
        validate_character_names('demo', tmp_path, terms={'沙龙成员': ('talents', 'passive1')})
