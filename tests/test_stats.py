import pytest

from gi_simulator import Buff, SimulationRequest, Skill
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


def test_requests_have_independent_empty_buff_lists():
    inputs = dict(character=make_character(), skill=Skill(name="Hit", multiplier=100, element="ice"))
    first, second = SimulationRequest(**inputs), SimulationRequest(**inputs)
    assert first.buffs == []
    first.buffs.append(Buff(name="Attack", flat_attack=10))
    assert second.buffs == []


def test_enka_character_is_used_directly_without_gear_duplication():
    # Enka's fight properties already contain equipped weapon/artifact stats.
    character = make_character(base_attack=140, crit_rate=0.15)
    stats = resolve_stats(character, {})
    assert stats["attack"] == pytest.approx(140)
    assert stats["crit_rate"] == pytest.approx(0.15)
