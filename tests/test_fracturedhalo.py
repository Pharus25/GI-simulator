"""支离轮光：精炼参数、战技 / 爆发后攻击力、护盾触发流电圣敕、月感电增伤、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, ShieldEvent, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.fractured_halo.definition import MECHANISMS
from gi_simulator.equipment.weapons.fractured_halo.mechanics import expire_fractured_halo
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.engine.reaction_runtime import prepare_reaction_damage
from gi_simulator.skills.ineffa import actions as ineffa

INEFFA = 10000116
XINGQIU = 10000025
SOURCE = 'weapon:fracturedhalo'


def request(refinement=1):
    return ActionRequest(action=ineffa.cast_skill(), party=[
        PartyMember(character=load_character('ineffa'), weapon=load_weapon('fracturedhalo', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def state(r):
    return r.equipment_states.get(INEFFA, EquipmentState()).effect(SOURCE)


def attack_buff(r):
    return [b for b in collect_member_buffs(r, 0) if b.name == '支离轮光']


def cast(r, action):
    r = r.model_copy(deep=True, update={'action': action, 'caster_index': 0, 'active_index': 0})
    return apply_action_result(r, calculate_action(r))


def lunar_bonus(r):
    damage = ReactionDamageRequest(reaction=Reaction.LUNAR_CHARGED, element='electro', contributors=[
        ReactionContributor(source_id=INEFFA), ReactionContributor(source_id=XINGQIU)])
    prepared = prepare_reaction_damage(r, damage)
    return {c.source_id: c.modifiers.get('damage_bonus', 0) for c in prepared.result.contributions}


def test_registration_and_mechanisms():
    registration = equipment_registration('weapon:fracturedhalo')
    assert registration.identity == 13515
    for refinement in range(1, 6):
        load_weapon('fracturedhalo', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_skill_opens_attack_and_shield_grants_edict(refinement):
    r = cast(request(refinement), ineffa.cast_skill())
    assert state(r).attack_active
    assert attack_buff(r)[0].attack_percent == pytest.approx((18 + 6 * refinement) / 100)
    # 伊涅芙战技在同一动作中展开护盾，护盾事件授予流电圣敕。
    assert state(r).edict_active
    bonus = lunar_bonus(r)
    expected = (30 + 10 * refinement) / 100
    assert bonus[INEFFA] >= expected and bonus[XINGQIU] >= expected


def test_shield_without_window_does_nothing():
    r = request()
    result = record_combat_events(r, [ShieldEvent(source_id='ineffa')])
    r = apply_action_result(r, result)
    assert not state(r).edict_active and not attack_buff(r)


def test_expiry_and_non_lunar_reactions():
    r = cast(request(), ineffa.cast_skill())
    assert not attack_buff(expire_fractured_halo(r, 'ineffa', 'attack'))
    cleared = expire_fractured_halo(r, 'ineffa', 'edict')
    assert lunar_bonus(cleared)[XINGQIU] < lunar_bonus(r)[XINGQIU]
    with pytest.raises(ValueError, match='holder'):
        expire_fractured_halo(r, 'xingqiu', 'attack')


def test_battle_windows_expire_after_20_seconds():
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('ineffa'), weapon=load_weapon('fracturedhalo')),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=1300)])], log_mode='full'))
    assert battle.completed, battle.error
    expiries = {e.details['key']: e.frame for e in battle.logs if e.kind == 'state_expire'
                and e.details['key'].startswith('fracturedhalo')}
    assert expiries['fracturedhalo.attack'] == 1200 and expiries['fracturedhalo.edict'] == 4 + 1200
