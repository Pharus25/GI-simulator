"""风鹰剑：精炼参数、攻击力、装备者受到伤害时触发（15 秒冷却），按帧战斗中治疗当前场上角色并在 1 帧后造成物理伤害。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          load_character, load_weapon, simulate_battle)
from gi_simulator.engine.health import settle_health
from gi_simulator.engine.member_stats import resolve_member_snapshot, resolve_member_stats
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.aquila_favonia.mechanics import expire_aquila
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.health import HealthChange, HealthState
from gi_simulator.skills.keqing import actions as keqing

KEQING, ZHONGLI = 10000042, 10000030
SOURCE = 'weapon:aquilafavonia'


def request(refinement=1):
    r = ActionRequest(action=keqing.cast_normal_attack(1), party=[
        PartyMember(character=load_character('keqing'), weapon=load_weapon('aquilafavonia', refinement=refinement)),
        PartyMember(character=load_character('zhongli'))])
    for i, m in enumerate(r.party):
        hp = resolve_member_stats(r, i)['hp']
        r.health_states[m.character.id] = HealthState(current=hp, maximum=hp)
    return r


def hurt(r, target, amount, reason='damage'):
    r = r.model_copy(deep=True)
    effects = ActionEffects()
    settle_health(r, [HealthChange(source_id=target, target_id=target, amount=-amount, reason=reason)], effects)
    return r, effects


def ready(r):
    return r.equipment_states.get(KEQING, EquipmentState()).effect(SOURCE).ready


def test_registration_and_mechanisms():
    registration = equipment_registration(SOURCE)
    assert registration.identity == 11501
    for mechanism in resolve(registration.mechanisms_loader):
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_attack(refinement):
    buffs = resolve_member_snapshot(request(refinement), 0).buffs
    assert sum(b.attack_percent for b in buffs if b.name == '风鹰剑') == pytest.approx((15 + 5 * refinement) / 100)


def test_trigger_and_cooldown():
    r, effects = hurt(request(), KEQING, 100)
    assert not ready(r)
    assert [(e.key, e.operation, e.duration) for e in effects.state_events] == [('aquila.cooldown', 'activate', 15)]
    # 冷却中再次受伤不触发。
    _, again = hurt(r, KEQING, 100)
    assert not again.state_events
    r = expire_aquila(r, 'keqing')
    assert ready(r)


def test_non_triggers():
    # 其他角色受伤、自身消耗生命值以外的变化（治疗）不触发。
    r, effects = hurt(request(), ZHONGLI, 100)
    assert ready(r) and not effects.state_events
    r = request()
    r.health_states[KEQING].current -= 500
    r, effects = hurt(r, KEQING, -100, reason='healing')
    assert ready(r) and not effects.state_events


def battle(**hit):
    party = [PartyMember(character=load_character('keqing'), weapon=load_weapon('aquilafavonia')),
             PartyMember(character=load_character('zhongli'))]
    steps = [ActionCommand(action='normal', **hit), ActionCommand(action='normal', **hit), Wait(frames=60)]
    return simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))


def test_battle_heal_and_damage():
    out = battle(incoming_damage=1000)
    assert out.completed, out.error
    hurt_frames = [e.frame for e in out.logs if e.kind == 'health' and e.details['reason'] == 'damage']
    heals = [e for e in out.logs if e.kind == 'healing' and e.actor == KEQING]
    procs = [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '风鹰剑·西风之鹰的抗争']
    # 两次受伤，第二次在 15 秒冷却中：只结算一次治疗和一次伤害。
    assert len(hurt_frames) == 2 and len(heals) == 1 and len(procs) == 1
    assert heals[0].frame == hurt_frames[0] and heals[0].details['target'] == KEQING
    assert procs[0].frame == hurt_frames[0] + 1 and procs[0].details['element'] == 'none'
    # 不受伤时不触发。
    quiet = battle()
    assert not [e for e in quiet.logs if e.kind == 'damage' and e.details['skill'] == '风鹰剑·西风之鹰的抗争']


def test_battle_shield_absorbs_without_trigger():
    party = [PartyMember(character=load_character('keqing'), weapon=load_weapon('aquilafavonia')),
             PartyMember(character=load_character('zhongli'))]
    steps = [Swap(actor='zhongli'), ActionCommand(action='skill_hold'), Swap(actor='keqing'),
             ActionCommand(action='normal', incoming_damage=100), Wait(frames=60)]
    out = simulate_battle(BattleRequest(party=party, rotations=[Rotation(steps=steps)], log_mode='full'))
    assert out.completed, out.error
    assert not [e for e in out.logs if e.kind == 'damage' and e.details['skill'] == '风鹰剑·西风之鹰的抗争']
