"""试作金珀：精炼参数、单次回能与治疗、按帧战斗中爆发后三次结算与对其他治疗类效果的联动。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          artifacts_from_stats, load_character, load_weapon, simulate_battle)
from gi_simulator.equipment.weapons.prototype_amber.definition import MECHANISMS
from gi_simulator.equipment.weapons.prototype_amber.mechanics import tick_effects
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.sucrose import actions as sucrose

SUCROSE = 10000043


def party(refinement=1, artifacts=None):
    return [PartyMember(character=load_character('sucrose'), weapon=load_weapon('prototypeamber', refinement=refinement),
                        artifacts=artifacts),
            PartyMember(character=load_character('xingqiu'))]


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:prototypeamber').identity == 14406
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_tick_effects(refinement):
    effects = tick_effects(ActionRequest(action=sucrose.cast_burst(), party=party(refinement)), SUCROSE)
    (energy,) = effects.energy_events
    assert energy.amount == pytest.approx(3.5 + .5 * refinement) and energy.target_id == SUCROSE
    (healing,) = effects.healings
    assert healing.target == 'party' and healing.scaling_owner == 'target'
    assert healing.healing.multiplier == pytest.approx((3.5 + .5 * refinement) / 100)


def battle(steps, artifacts=None):
    return simulate_battle(BattleRequest(party=party(artifacts=artifacts), rotations=[Rotation(steps=steps)],
                                         log_mode='full'))


def test_battle_three_ticks_after_burst():
    out = battle([ActionCommand(action='burst'), Swap(actor='xingqiu'), Wait(frames=400)])
    assert out.completed, out.error
    start = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'burst')
    energy = [e.frame for e in out.logs if e.kind == 'energy' and e.details['reason'] == '试作金珀']
    assert energy == [start + 120, start + 240, start + 360]
    healed = [e for e in out.logs if e.kind == 'healing']
    assert len(healed) == 6 and {e.details['target'] for e in healed} == {SUCROSE, 10000025}


def test_battle_no_ticks_for_skill():
    out = battle([ActionCommand(action='skill'), Wait(frames=400)])
    assert out.completed, out.error
    assert not [e for e in out.logs if e.kind == 'energy' and e.details['reason'] == '试作金珀']


def test_battle_ticks_count_as_holder_healing():
    song = artifacts_from_stats(main_stats=dict(sands='hp_percent', goblet='hp_percent', circlet='healing_bonus'),
                                substats={}, sets={'songofdayspast': 4})
    out = battle([ActionCommand(action='burst'), Wait(frames=200)], artifacts=song)
    assert out.completed, out.error
    assert out.final_state['equipment'][str(SUCROSE)]['effects']['artifact:songofdayspast']['yearning']
