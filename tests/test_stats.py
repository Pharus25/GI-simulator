import pytest

from gi_simulator import Artifact, Buff, CharacterBuild, Element, StatBonus, Team, Weapon
from gi_simulator.engine.stats import resolve_stats, sum_buffs


def test_buffs_are_summed_and_applied_to_base_stats():
    character = CharacterBuild(
        element=Element.PYRO, base_attack=100, base_hp=1000, base_defense=500,
        attack_percent=0.1, flat_attack=20,
    )
    buffs = sum_buffs([
        Buff(name="A", attack_percent=0.2, flat_attack=10),
        Buff(name="B", attack_percent=0.1, flat_attack=5),
    ])
    assert buffs["attack_percent"] == pytest.approx(0.3)
    assert resolve_stats(character, buffs)["attack"] == pytest.approx(175)


def test_team_defaults_to_no_buffs():
    assert Team().buffs == []


def test_weapon_and_artifact_stats_are_included_in_resolved_stats():
    character = CharacterBuild(
        element=Element.PYRO, base_attack=100, base_hp=1000, base_defense=500,
        weapon=Weapon(name="Test weapon", base_attack=40,
                      secondary_stats=StatBonus(crit_rate=0.1)),
        artifacts=[Artifact(slot="goblet", main_stat=StatBonus(attack_percent=0.2))],
    )
    stats = resolve_stats(character, {})
    assert stats["attack"] == pytest.approx(168)
    assert stats["crit_rate"] == pytest.approx(0.15)
