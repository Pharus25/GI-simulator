import pytest

from enka.enums.gi import Element
from gi_simulator import Enemy, Reaction, SimulationRequest, Skill, calculate_damage
from enka_helpers import make_character


def make_request(reaction=None, mastery=0):
    return SimulationRequest(
        character=make_character(element=Element.PYRO, elemental_mastery=mastery),
        skill=Skill(name="Hit", multiplier=100, element=Element.PYRO),
        enemy=Enemy(level=1, resistance=0),
        reaction=reaction,
    )


def test_vaporize_melt_and_no_reaction_multipliers():
    plain = calculate_damage(make_request()).non_critical
    vaporize = calculate_damage(make_request(Reaction.VAPORIZE)).non_critical
    melt = calculate_damage(make_request(Reaction.MELT)).non_critical
    assert vaporize / plain == pytest.approx(1.5)
    assert melt / plain == pytest.approx(2.0)


def test_reaction_mastery_increases_amplifying_reaction():
    assert calculate_damage(make_request(Reaction.VAPORIZE, mastery=200)).breakdown.reaction_multiplier > 1.5
