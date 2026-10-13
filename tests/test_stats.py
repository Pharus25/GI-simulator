import pytest

from gi_simulator import Buff, Team
from gi_simulator.engine.stats import resolve_stats, sum_buffs
from enka_helpers import make_character


def test_buffs_are_summed_and_applied_to_enka_fight_properties():
    character = make_character(attack_percent=0.1, flat_attack=20)
    buffs = sum_buffs([
        Buff(name="A", attack_percent=0.2, flat_attack=10),
        Buff(name="B", attack_percent=0.1, flat_attack=5),
    ])
    assert buffs["attack_percent"] == pytest.approx(0.3)
    assert resolve_stats(character, buffs)["attack"] == pytest.approx(175)


def test_team_defaults_to_no_buffs():
    assert Team().buffs == []


def test_enka_character_is_used_directly_without_gear_duplication():
    # Enka's fight properties already contain equipped weapon/artifact stats.
    character = make_character(base_attack=140, crit_rate=0.15)
    stats = resolve_stats(character, {})
    assert stats["attack"] == pytest.approx(140)
    assert stats["crit_rate"] == pytest.approx(0.15)
