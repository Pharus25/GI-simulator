"""祭礼剑：精炼参数、显式确认、触发条件、限频与按帧战斗中的冷却重置。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, HitContext, PartyMember, Rotation, Wait,
                          calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.equipment.weapons.sacrificial_sword.definition import MECHANISMS
from gi_simulator.equipment.weapons.sacrificial_sword.models import SacrificialInputs
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.skill import Skill
from gi_simulator.skills.xingqiu import actions as xingqiu

SOURCE = 'weapon:sacrificialsword'


def request(refinement=1, *, action=None, inputs=None, active=0):
    contexts = None
    if inputs is not None:
        contexts = [HitContext(equipment_inputs={'xingqiu': {SOURCE: SacrificialInputs(**inputs)}}) for _ in range(2)]
    return ActionRequest(action=action or xingqiu.cast_skill(), active_index=active, hit_contexts=contexts, party=[
        PartyMember(character=load_character('xingqiu'), weapon=load_weapon('sacrificialsword', refinement=refinement)),
        PartyMember(character=load_character('kaeya'))])


def resets(result):
    return [e for e in result.state_events if e.key == 'sacrificial.reset']


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:sacrificialsword').identity == 11403
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement,probability,cooldown', [(1, 40, 30), (2, 50, 26), (3, 60, 22), (4, 70, 19), (5, 80, 16)])
def test_refinement_parameters(refinement, probability, cooldown):
    from gi_simulator.equipment.weapons.builds import resolve_weapon_properties
    assert resolve_weapon_properties(load_weapon('sacrificialsword', refinement=refinement))[3] == [probability, cooldown]


def test_explicit_confirmation_required_and_success():
    with pytest.raises(ValueError, match='ready'):
        calculate_action(request())
    with pytest.raises(ValueError, match='probability'):
        calculate_action(request(inputs={'ready': True}))
    result = calculate_action(request(inputs={'ready': True, 'proc': True}))
    # 两段战技伤害各自检查；第一段触发后限频生效，调用方的第二段输入同样确认。
    assert resets(result)
    cooldown = [e for e in result.state_events if e.key == 'sacrificial.cooldown']
    assert cooldown and cooldown[0].duration == 30


@pytest.mark.parametrize('inputs', [{'ready': False}, {'ready': True, 'proc': False}])
def test_not_ready_or_failed_roll(inputs):
    assert not resets(calculate_action(request(inputs=inputs)))


def test_only_skill_damage_on_field_holder():
    normal = calculate_action(request(action=xingqiu.cast_normal_attack(1)))
    assert not resets(normal)
    off = calculate_action(request(inputs={'ready': True, 'proc': True}, active=1))
    assert not resets(off)


def battle(seed, refinement=5):
    r = BattleRequest(party=[PartyMember(character=load_character('xingqiu'),
                                         weapon=load_weapon('sacrificialsword', refinement=refinement))],
                      rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=10),
                                                 ActionCommand(action='skill')])], seed=seed, log_mode='full')
    return simulate_battle(r)


def test_battle_reset_lets_skill_recast_and_is_seeded():
    # R1：每段 40%，战技两段伤害各判定一次。
    outcomes = {seed: battle(seed, refinement=1) for seed in range(30)}
    succeeded = [s for s, out in outcomes.items() if out.completed]
    failed = [s for s, out in outcomes.items() if not out.completed]
    assert succeeded and failed
    for seed in succeeded:
        out = outcomes[seed]
        assert any(e.kind == 'cooldown' and e.details.get('reset') for e in out.logs)
        gate = [e for e in out.logs if e.kind == 'state' and e.details['key'] == 'sacrificial.cooldown']
        assert gate and gate[0].details['duration'] == 30
    assert all('cooldown' in outcomes[s].error for s in failed)
    assert battle(succeeded[0], refinement=1).total_damage == outcomes[succeeded[0]].total_damage


def test_battle_gate_blocks_second_reset():
    r = BattleRequest(party=[PartyMember(character=load_character('xingqiu'),
                                         weapon=load_weapon('sacrificialsword', refinement=5))],
                      rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=10),
                                                 ActionCommand(action='skill'), Wait(frames=10),
                                                 ActionCommand(action='skill')])], seed=0, log_mode='full')
    for seed in range(12):
        out = simulate_battle(r.model_copy(update={'seed': seed}))
        assert not out.completed  # 16 秒限频内不会第二次重置
        assert sum(1 for e in out.logs if e.kind == 'cooldown' and e.details.get('reset')) <= 1
