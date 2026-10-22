import pytest

from enka.enums.gi import Element
from enka.enums.gi import FightPropType
from gi_simulator import Buff, Enemy, SimulationRequest, Skill, Team, calculate_damage
from enka_helpers import make_character


def test_attack_skill_damage_and_critical_expectation():
    request = SimulationRequest(
        character=make_character(crit_rate=0.5, crit_damage=1.0),
        skill=Skill(name="Hit", multiplier=200, element=Element.PYRO),
        enemy=Enemy(level=90, resistance=0),
    )
    result = calculate_damage(request)
    assert result.non_critical == pytest.approx(100)
    assert result.critical == pytest.approx(200)
    assert result.expected == pytest.approx(150)


def test_buffs_and_enemy_defenses_affect_damage():
    character = make_character()
    request = SimulationRequest(
        character=character,
        skill=Skill(name="Hit", multiplier=1, element=Element.PYRO),
        enemy=Enemy(level=90, resistance=10),
        team=Team(buffs=[Buff(name="Buff", attack_percent=100, damage_bonus=50)]),
    )
    buffed_result = calculate_damage(request)
    request.team.buffs = []
    assert buffed_result.non_critical > calculate_damage(request).non_critical


def test_hp_scaling_skill_uses_enka_hp_properties():
    character = make_character(base_hp=1000)
    character.stats[FightPropType.FIGHT_PROP_BASE_ATTACK].value = 1
    request = SimulationRequest(
        character=character,
        skill=Skill(name="HP hit", scaling_stat="hp", multiplier=10, element=Element.HYDRO),
        enemy=Enemy(level=1, resistance=0),
    )
    result = calculate_damage(request)
    assert result.breakdown.scaling_stat_value == pytest.approx(1000)
    assert result.breakdown.skill_multiplier == pytest.approx(0.1)


@pytest.mark.parametrize("element, expected_bonus", [
    (Element.NONE, 1.5),
    (Element.PYRO, 1.4),
])
def test_physical_bonus_applies_only_to_physical_hits(element, expected_bonus):
    from enka.models.gi import FightProp

    character = make_character()
    prop = FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT
    character.stats[prop] = FightProp(type=prop, value=0.3)
    request = SimulationRequest(
        character=character,
        skill=Skill(name="Hit", multiplier=100, element=element),
        enemy=Enemy(level=90, resistance=0),
        team=Team(buffs=[Buff(
            name="Bonuses", all_elemental_damage_bonus=40,
            elemental_damage_bonus={Element.NONE: 20},
        )]),
    )
    result = calculate_damage(request)
    assert result.breakdown.damage_bonus_multiplier == pytest.approx(expected_bonus)
    assert result.non_critical == pytest.approx(50 * expected_bonus)
