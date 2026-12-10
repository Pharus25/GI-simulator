"""裁叶萃光：精炼参数、「裁叶」获得与消耗、在场条件与按帧到期。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, artifacts_from_stats, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.equipment.weapons.foliar_incision.definition import MECHANISMS, SOURCE
from gi_simulator.equipment.weapons.foliar_incision.mechanics import expire_foliar
from gi_simulator.equipment.weapons.foliar_incision.models import FoliarIncisionState
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.skills.alhaitham import actions as al

ID = 10000078
BUILD = artifacts_from_stats(main_stats=dict(sands='elemental_mastery', goblet='dendro_damage_bonus', circlet='crit_rate'),
                             substats={'elemental_mastery': 80})


def request(refinement=1, mirrors=1, active=0):
    r = ActionRequest(action=al.cast_normal_attack(1), active_index=active, party=[
        PartyMember(character=load_character('alhaitham'), weapon=load_weapon('lightoffoliarincision', refinement=refinement),
                    artifacts=BUILD),
        PartyMember(character=load_character('nahida'))])
    from gi_simulator.skills.alhaitham.mechanics import initialize_state
    initialize_state(r)
    r.character_states[ID].mirrors = mirrors
    return r


def step(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'hit': True})
    result = calculate_action(r)
    return apply_action_result(r, result), result


def foliar(r):
    state = r.equipment_states.get(ID)
    return state.effect(SOURCE) if state is not None else FoliarIncisionState()


def additions(result):
    return [sum(u.values['additive_base_damage'] for u in d.buff_usages if u.origin.mechanism_id == f'{SOURCE}.damage')
            for d in result.damages]


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:lightoffoliarincision').identity == 11512
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_crit_rate_and_damage_ratio(refinement):
    r = request(refinement)
    crit = [b for b in resolve_member_snapshot(r, 0).buffs if b.name == '裁叶萃光']
    assert [b.crit_rate for b in crit] == [pytest.approx((3 + refinement) / 100)]
    r, gain = step(r, al.cast_normal_attack(1))
    assert additions(gain) == [0] and foliar(r).uses == 28 and not foliar(r).ready
    assert sorted(e.key for e in gain.state_events) == ['lightoffoliarincision.icd', 'lightoffoliarincision.window']
    em = resolve_member_stats(r, 0)['elemental_mastery']
    assert em > 0
    _, hit = step(r, al.cast_projection(1))
    assert additions(hit) == [pytest.approx(em * (0.9 + 0.3 * refinement))]
    assert hit.damages[0].breakdown.additive_base_damage > additions(hit)[0]  # 另含光幕自身的元素精通伤害


def test_physical_normal_does_not_gain_and_uses_run_out():
    r, plain = step(request(mirrors=0), al.cast_normal_attack(1))
    assert foliar(r).uses == 0 and foliar(r).ready and additions(plain) == [0]
    r, _ = step(request(), al.cast_normal_attack(1))
    for _ in range(13):
        r, _ = step(r, al.cast_normal_attack(3))  # 两次伤害：13 × 2 = 26 次
    assert foliar(r).uses == 2
    r, last = step(r, al.cast_normal_attack(3))
    assert all(additions(last)) and foliar(r).uses == 0
    assert [e.operation for e in last.state_events if e.key == 'lightoffoliarincision.window'] == ['clear']
    _, after = step(r, al.cast_normal_attack(1))
    assert additions(after) == [0]  # 获得间隔未结束，也不再加成
    # 爆发与重击不享受也不消耗。
    r, _ = step(request(), al.cast_normal_attack(1))
    r, burst = step(r, al.cast_burst())
    assert not any(additions(burst)) and foliar(r).uses == 28


def test_off_field_and_expiry():
    r, _ = step(request(active=1), al.cast_normal_attack(1))
    assert foliar(r).ready
    r, _ = step(request(), al.cast_normal_attack(1))
    r = expire_foliar(r, ID, 'window')
    assert foliar(r).uses == 0 and not foliar(r).ready
    assert foliar(expire_foliar(r, ID, 'icd')).ready


def test_battle_window_expires():
    out = simulate_battle(BattleRequest(party=[
        PartyMember(character=load_character('alhaitham'), weapon=load_weapon('lightoffoliarincision')),
        PartyMember(character=load_character('nahida'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), ActionCommand(action='normal_attack_1'),
                                   Swap(actor='nahida'), Wait(frames=800)])], log_mode='full'))
    assert out.completed, out.error
    expiries = {e.details['key']: e.frame for e in out.logs if e.kind == 'state_expire'
                and e.details['key'].startswith('lightoffoliarincision')}
    gained = 27 + 11
    assert expiries == {'lightoffoliarincision.window': gained + 720, 'lightoffoliarincision.icd': gained + 720}
