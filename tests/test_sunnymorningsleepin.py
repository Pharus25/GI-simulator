"""寝正月初晴：精炼参数、扩散/战技/爆发三项元素精通、在场条件、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Swap,
                          Wait, apply_action_result, calculate_action, load_character, load_weapon,
                          record_combat_events, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.sunny_morning_sleep_in.definition import MECHANISMS
from gi_simulator.equipment.weapons.sunny_morning_sleep_in.mechanics import expire_sunny_morning
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.sucrose import actions as sucrose

SUCROSE = 10000043
KEY = 'sunnymorningsleepin'
SOURCE = f'weapon:{KEY}'


def request(refinement=1, active=0):
    return ActionRequest(action=sucrose.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('sucrose'), weapon=load_weapon(KEY, refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, **update})
    result = calculate_action(r)
    return apply_action_result(r, result)


def swirl(r, source='sucrose', reaction='swirl', elements=('anemo', 'hydro')):
    return apply_action_result(r, record_combat_events(r, [ReactionEvent(source_id=source, reaction=reaction,
                                                                         elements=list(elements))]))


def state(r):
    return r.equipment_states.get(SUCROSE, EquipmentState()).effect(SOURCE)


def mastery(r):
    return {b.name: b.elemental_mastery for b in collect_member_buffs(r, 0) if b.name.startswith('寝正月初晴')}


def test_registration_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 14518
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r = swirl(step(step(request(refinement), sucrose.cast_skill()), sucrose.cast_burst()))
    r = step(r, sucrose.cast_field_tick())
    scale = .75 + .25 * refinement
    assert mastery(r) == {'寝正月初晴·扩散': pytest.approx(120 * scale), '寝正月初晴·元素战技': pytest.approx(96 * scale),
                          '寝正月初晴·元素爆发': pytest.approx(32 * scale)}


def test_conditions_and_expiry():
    assert not mastery(step(request(), sucrose.cast_normal_attack(1)))
    assert not mastery(step(request(), sucrose.cast_skill(), hit=False))
    assert not mastery(swirl(request(), source='xingqiu'))
    assert not mastery(swirl(request(active=1)))
    r = swirl(request(), reaction='stellar_swirl', elements=('anemo', 'cryo'))
    assert state(r).swirl and not state(expire_sunny_morning(r, 'sucrose', 'swirl')).swirl
    r = step(request(), sucrose.cast_skill())
    assert state(r).skill and not state(expire_sunny_morning(r, 'sucrose', 'skill')).skill


def test_battle_skill_window_expires():
    def run(steps):
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('sucrose'), weapon=load_weapon(KEY)),
                   PartyMember(character=load_character('xingqiu'))],
            rotations=[Rotation(steps=steps)], log_mode='full'))
        assert out.completed, out.error
        return out.final_state['equipment'][str(SUCROSE)]['effects'][SOURCE]
    assert run([ActionCommand(action='skill'), Wait(frames=60)])['skill']
    final = run([ActionCommand(action='skill'), Wait(frames=60 + 9 * 60)])
    assert not final['skill']
