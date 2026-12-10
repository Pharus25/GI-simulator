import pytest

from enka.enums.gi import Element
from gi_simulator import Buff, Enemy, Reaction, SimulationRequest, Skill, calculate_damage
from gi_simulator.engine.reactions import amplifying_multiplier, shatter_base_damage
from enka_helpers import make_character


def make_request(reaction=None, mastery=0, element=Element.PYRO, reaction_bonus=0):
    return SimulationRequest(
        character=make_character(element=element, elemental_mastery=mastery),
        skill=Skill(name="Hit", multiplier=100, element=element),
        enemy=Enemy(level=1, resistance=0),
        reaction=reaction,
        buffs=[Buff(name='Reaction bonus', reaction_bonus=reaction_bonus)],
    )


def test_vaporize_melt_and_no_reaction_multipliers():
    plain = calculate_damage(make_request()).non_critical
    vaporize = calculate_damage(make_request(Reaction.VAPORIZE)).non_critical
    melt = calculate_damage(make_request(Reaction.MELT)).non_critical
    assert vaporize / plain == pytest.approx(1.5)
    assert melt / plain == pytest.approx(2.0)


def test_reaction_mastery_increases_amplifying_reaction():
    assert calculate_damage(make_request(Reaction.VAPORIZE, mastery=200)).breakdown.reaction_multiplier > 1.5


@pytest.mark.parametrize('reaction,element,base', [
    (Reaction.VAPORIZE, Element.PYRO, 1.5),
    (Reaction.VAPORIZE, Element.HYDRO, 2.0),
    (Reaction.MELT, Element.CRYO, 1.5),
    (Reaction.MELT, Element.PYRO, 2.0),
])
@pytest.mark.parametrize('mastery,bonus,factor', [
    (0, 0, 1), (200, 0, 1.3475), (0, 20, 1.2), (200, 20, 1.5475),
])
def test_amplifying_reaction_values(reaction, element, base, mastery, bonus, factor):
    result = calculate_damage(make_request(reaction, mastery, element, bonus))
    plain = calculate_damage(make_request(element=element))
    assert result.breakdown.reaction_multiplier == pytest.approx(base * factor)
    assert result.non_critical / plain.non_critical == pytest.approx(base * factor)


def test_no_reaction_ignores_mastery_and_reaction_bonus():
    result = calculate_damage(make_request(mastery=200, reaction_bonus=20))
    assert result.breakdown.reaction_multiplier == 1.0


@pytest.mark.parametrize('reaction,element,message', [
    (Reaction.SWIRL, Element.ANEMO, 'Skill damage supports only vaporize/melt'),
    (Reaction.VAPORIZE, Element.CRYO, 'vaporize cannot be triggered by a cryo hit'),
    (Reaction.MELT, Element.HYDRO, 'melt cannot be triggered by a hydro hit'),
])
def test_invalid_amplifying_reactions(reaction, element, message):
    with pytest.raises(ValueError, match=message):
        amplifying_multiplier(reaction, element, 0, 0)


@pytest.mark.parametrize('level,mastery,expected', [
    (1, 0, 51.496818000000005), (1, 200, 126.40128054545455),
    (90, 0, 4340.5605), (90, 200, 10654.103045454545),
    (100, 0, 5024.4276), (100, 200, 12332.685927272727),
    (101, 0, 5024.4276), (101, 200, 12332.685927272727),
])
def test_shatter_base_damage_regression(level, mastery, expected):
    # Fixed outputs captured from the battle adapter before extracting its formula.
    assert shatter_base_damage(level, mastery) == expected
