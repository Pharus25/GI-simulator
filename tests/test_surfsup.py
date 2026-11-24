"""冲浪时光：精炼参数、施放战技后的炽夏、普攻移除与蒸发增加、在场条件、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, ReactionEvent, Rotation, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.surfs_up.definition import MECHANISMS
from gi_simulator.equipment.weapons.surfs_up.mechanics import expire_in_place
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.mualani import actions as mualani
from gi_simulator.skills.mualani.mechanics import gain_momentum

MUALANI = 10000102
KEY = 'surfsup'
SOURCE = f'weapon:{KEY}'


def request(refinement=1, active=0):
    return ActionRequest(action=mualani.cast_skill(), active_index=active, party=[
        PartyMember(character=load_character('mualani'), weapon=load_weapon(KEY, refinement=refinement)),
        PartyMember(character=load_character('bennett'))])


def step(r, action, **update):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, **update})
    return apply_action_result(r, calculate_action(r))


def vaporize(r, source='mualani'):
    return apply_action_result(r, record_combat_events(r, [ReactionEvent(source_id=source, reaction='vaporize',
                                                                         elements=['hydro', 'pyro'])]))


def state(r):
    return r.equipment_states.get(MUALANI, EquipmentState()).effect(SOURCE)


def buffs(r):
    return {b.name: b for b in resolve_member_snapshot(r, 0, damage_type='normal').buffs if b.name.startswith('冲浪时光')}


def expire(r, key):
    r = r.model_copy(deep=True)
    expire_in_place(r.equipment_states[MUALANI].effect(SOURCE), key)
    return r


def test_registration_and_mechanisms():
    assert equipment_registration(SOURCE).identity == 14516
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_refinement_parameters(refinement):
    r = step(request(refinement), mualani.cast_skill())
    found = buffs(r)
    assert found['冲浪时光'].hp_percent == pytest.approx((.15 + .05 * refinement))
    stacks = found['冲浪时光·炽夏']
    assert stacks.damage_bonus == pytest.approx(4 * (.09 + .03 * refinement)) and stacks.damage_types == ['normal']


def test_lose_gain_and_limits():
    r = step(request(), mualani.cast_skill())
    assert state(r).active and state(r).stacks == 4 and not state(r).ready
    r = step(r, mualani.cast_bite())
    assert state(r).stacks == 3 and not state(r).lose_ready
    r = vaporize(r)
    assert state(r).stacks == 4 and not state(r).gain_ready
    r = vaporize(expire(r, 'surfsup.gain'))
    assert state(r).stacks == 5 and buffs(r)['冲浪时光·炽夏'].damage_bonus == pytest.approx(.48)
    assert state(expire(r, 'surfsup.overflow')).stacks == 4
    # 其他角色的蒸发、装备者不在场时不增加；15 秒内再次施放战技不刷新。
    r = expire(expire(r, 'surfsup.overflow'), 'surfsup.gain')
    assert state(vaporize(r, 'bennett')).stacks == 4
    assert state(vaporize(r.model_copy(update={'active_index': 1}))).stacks == 4
    r = step(r, mualani.cast_skill_exit())
    assert state(r).stacks == 4 and not state(r).ready
    assert not buffs(expire(r, 'surfsup.window')).get('冲浪时光·炽夏')


def test_off_field_cast_and_explicit_bite():
    r = step(request(active=1), mualani.cast_skill())
    assert not state(r).active
    r = step(request(), mualani.cast_skill())
    for _ in range(3):
        gain_momentum(r.character_states[MUALANI])
    result = calculate_action(r.model_copy(deep=True, update={'action': mualani.cast_bite(surging=True)}))
    assert any(u.name == '冲浪时光·炽夏' for u in result.damages[0].buff_usages)


def test_battle_window_expires():
    def run(wait):
        out = simulate_battle(BattleRequest(
            party=[PartyMember(character=load_character('mualani'), weapon=load_weapon(KEY)),
                   PartyMember(character=load_character('bennett'))],
            rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='walk_90'),
                                       ActionCommand(action='normal'), Wait(frames=wait)])], log_mode='full'))
        assert out.completed, out.error
        return out.final_state['equipment'][str(MUALANI)]['effects'][SOURCE]
    early = run(60)
    assert early['active'] and early['stacks'] == 3
    late = run(14 * 60)
    assert not late['active'] and late['stacks'] == 0
