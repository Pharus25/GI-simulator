import pytest

from gi_simulator import (
    Buff, CharacterBuild, Element, Enemy, SimulationRequest, Skill, Team,
    calculate_damage,
)


def test_attack_skill_damage_and_critical_expectation():
    request = SimulationRequest(
        character=CharacterBuild(
            level=90, element=Element.PYRO, base_attack=100, base_hp=1000,
            base_defense=500, crit_rate=0.5, crit_damage=1.0,
        ),
        skill=Skill(name="Hit", multiplier=2.0, element=Element.PYRO),
        enemy=Enemy(level=90, resistance=0),
    )
    result = calculate_damage(request)
    assert result.non_critical == pytest.approx(100)
    assert result.critical == pytest.approx(200)
    assert result.expected == pytest.approx(150)
    assert result.breakdown.raw_damage == pytest.approx(200)


def test_buffs_and_enemy_defenses_affect_damage():
    request = SimulationRequest(
        character=CharacterBuild(element=Element.PYRO, base_attack=100, base_hp=1, base_defense=1),
        skill=Skill(name="Hit", multiplier=1, element=Element.PYRO),
        enemy=Enemy(level=90, resistance=0.1),
        team=Team(buffs=[Buff(name="Buff", attack_percent=1, damage_bonus=0.5)]),
    )
    buffed_result = calculate_damage(request)
    request.team.buffs = []
    assert buffed_result.non_critical > calculate_damage(request).non_critical


def test_hp_scaling_skill_uses_resolved_hp():
    request = SimulationRequest(
        character=CharacterBuild(element=Element.HYDRO, base_attack=1, base_hp=1000, base_defense=1),
        skill=Skill(name="HP hit", scaling_stat="hp", multiplier=0.1, element=Element.HYDRO),
        enemy=Enemy(level=1, resistance=0),
    )
    assert calculate_damage(request).breakdown.raw_damage == pytest.approx(100)
