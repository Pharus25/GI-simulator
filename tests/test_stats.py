import pytest

from gi_simulator import Buff
from gi_simulator.engine.stats import resolve_stats, sum_buffs
from enka_helpers import make_character


def test_buffs_are_summed_and_applied_to_enka_fight_properties():
    character = make_character(attack_percent=0.1)
    buffs = sum_buffs([
        Buff(name="A", attack_percent=20, flat_attack=10),
        Buff(name="B", attack_percent=10, flat_attack=5),
    ])
    assert buffs["attack_percent"] == pytest.approx(0.3)
    assert resolve_stats(character, buffs)["attack"] == pytest.approx(155)
