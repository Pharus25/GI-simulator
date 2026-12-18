"""Enemy resistance: one default value plus optional per-element overrides."""
import pytest
from enka.enums.gi import Element
from pydantic import ValidationError

from gi_simulator import (
    ActionCommand, ActionTiming, BattleRequest, Enemy, PartyMember, Rotation, SimulationRequest,
    Skill, Wait, calculate_damage, load_character,
)
from gi_simulator.battle.runtime import Battle
from enka_helpers import make_character


def test_scalar_resistance_is_unchanged():
    enemy = Enemy(resistance=25)
    assert enemy.resistance == .25 and enemy.element_resistance == {}
    assert all(enemy.resistance_for(element) == .25 for element in Element)
    assert Enemy().resistance == .1


def test_mapping_shorthand_sets_default_and_overrides():
    enemy = Enemy(resistance={'default': 10, 'cryo': 50, 'physical': 30, Element.HYDRO.value: -20})
    assert enemy.resistance == pytest.approx(.1)
    assert enemy.element_resistance == {Element.CRYO: .5, Element.NONE: .3, Element.HYDRO: -.2}
    assert enemy.resistance_for(Element.CRYO) == .5
    assert enemy.resistance_for('none') == .3 and enemy.resistance_for('physical') == .3
    assert enemy.resistance_for('hydro') == -.2
    assert enemy.resistance_for(Element.PYRO) == pytest.approx(.1)


def test_mapping_without_default_keeps_the_ten_percent_default():
    enemy = Enemy(resistance={'electro': 70})
    assert enemy.resistance == pytest.approx(.1)
    assert enemy.resistance_for('electro') == pytest.approx(.7)


def test_explicit_element_field_is_equivalent():
    assert Enemy(resistance=10, element_resistance={'cryo': 50}) == Enemy(resistance={'default': 10, 'cryo': 50})


@pytest.mark.parametrize('data, message', [
    ({'resistance': {'fire_ice': 10}}, 'Unknown resistance element'),
    ({'resistance': {'cryo': 10, Element.CRYO.value: 20}}, 'Duplicate resistance element'),
    ({'resistance': {'cryo': 10}, 'element_resistance': {'pyro': 10}}, 'not both'),
    ({'resistance': {'cryo': 1001}}, 'less than or equal'),
    ({'resistance': {'default': -101}}, 'greater than or equal'),
])
def test_invalid_resistance_inputs(data, message):
    with pytest.raises(ValidationError, match=message):
        Enemy.model_validate(data)


def test_direct_damage_uses_the_hit_element_resistance():
    def hit(element, enemy):
        return calculate_damage(SimulationRequest(
            character=make_character(), skill=Skill(name='Hit', multiplier=100, element=element),
            enemy=enemy)).non_critical

    mixed = Enemy(resistance={'default': 10, 'cryo': 50})
    assert hit(Element.CRYO, mixed) == pytest.approx(hit(Element.CRYO, Enemy(resistance=50)))
    assert hit(Element.PYRO, mixed) == pytest.approx(hit(Element.PYRO, Enemy(resistance=10)))
    assert hit(Element.CRYO, mixed) / hit(Element.PYRO, mixed) == pytest.approx(.5 / .9)


def _shatter_battle(enemy):
    steps = [ActionCommand(
        action=Skill(name=element, multiplier=100, element=element),
        timing=ActionTiming(duration_frames=20, hit_frames=[10], blunt=element == 'none'),
    ) for element in ['hydro', 'cryo', 'none']]
    member = PartyMember(character=load_character('skirk', level=90), constellation=0)
    out = Battle(BattleRequest(party=[member], rotations=[Rotation(steps=steps)], enemy=enemy)).run()
    assert out.completed, out.error
    return out.damage_by_skill


def test_battle_hits_and_reactions_use_their_own_element():
    mixed = _shatter_battle(Enemy(resistance={'default': 0, 'physical': 80}))
    flat = _shatter_battle(Enemy(resistance=0))
    physical = _shatter_battle(Enemy(resistance=80))
    assert mixed['hydro'] == pytest.approx(flat['hydro'])
    assert mixed['cryo'] == pytest.approx(flat['cryo'])
    # The blunt hit and the physical shatter reaction both read physical resistance.
    assert mixed['none'] == pytest.approx(physical['none'])
    assert mixed['shatter'] == pytest.approx(physical['shatter'])
    assert mixed['shatter'] == pytest.approx(flat['shatter'] / 4.2)


def test_battle_json_round_trips_in_input_units():
    enemy = Enemy(level=95, resistance={'default': 10, 'cryo': 50, 'physical': 30})
    request = BattleRequest(party=[dict(character='skirk')], rotations=[Rotation(steps=[Wait(frames=1)])],
                            enemy=enemy)
    dumped = request.model_dump(mode='json')['enemy']
    assert dumped == {'level': 95, 'hp': None, 'slime': False, 'resistance': pytest.approx(10),
                      'element_resistance': {Element.CRYO.value: 50, Element.NONE.value: 30}}
    assert Enemy.model_validate(dumped) == enemy
