import pytest

from enka.enums.gi import Element
from enka.enums.gi import FightPropType
from gi_simulator import Buff, Enemy, SimulationRequest, Skill, Team, calculate_damage
from enka_helpers import make_character


def test_attack_skill_damage_and_critical_expectation():
    request = SimulationRequest(
        character=make_character(crit_rate=0.5, crit_damage=1.0),
        skill=Skill(name="Hit", multiplier=2.0, element=Element.PYRO),
        enemy=Enemy(level=90, resistance=0),
    )
    result = calculate_damage(request)
    assert result.non_critical == pytest.approx(100)
    assert result.critical == pytest.approx(200)
    assert result.expected == pytest.approx(150)
    assert result.breakdown.raw_damage == pytest.approx(200)


def test_buffs_and_enemy_defenses_affect_damage():
    character = make_character()
    request = SimulationRequest(
        character=character,
        skill=Skill(name="Hit", multiplier=1, element=Element.PYRO),
        enemy=Enemy(level=90, resistance=0.1),
        team=Team(buffs=[Buff(name="Buff", attack_percent=1, damage_bonus=0.5)]),
    )
    buffed_result = calculate_damage(request)
    request.team.buffs = []
    assert buffed_result.non_critical > calculate_damage(request).non_critical


def test_hp_scaling_skill_uses_enka_hp_properties():
    character = make_character(base_hp=1000)
    character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value = 1
    request = SimulationRequest(
        character=character,
        skill=Skill(name="HP hit", scaling_stat="hp", multiplier=0.1, element=Element.HYDRO),
        enemy=Enemy(level=1, resistance=0),
    )
    assert calculate_damage(request).breakdown.raw_damage == pytest.approx(100)
