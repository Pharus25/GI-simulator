from gi_simulator.skills import escoffier
import pytest
from pydantic import ValidationError

from enka.enums.gi import Element
from gi_simulator import Skill


def test_bundled_skill_json_loads_as_model():
    skill = escoffier.normal_attack_1()
    assert isinstance(skill, Skill)
    assert skill.multiplier == pytest.approx(1.019031)
    assert skill.element == Element.NONE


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

    record = loader._CharacterConfig(
        id=1, name="Test", level=90, element="ice", stats=values,
    )
    monkeypatch.setattr(loader, "_load_record", lambda *args: record)
    stats = resolve_stats(loader.load_character("test"), {})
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
