"""血染荒城：精炼参数、爆发后月感电增伤、荒落的挽歌暴伤与回能、限频、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.engine.reaction_runtime import prepare_reaction_damage
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.bloodsoaked_ruins.definition import MECHANISMS
from gi_simulator.equipment.weapons.bloodsoaked_ruins.mechanics import expire_bloodsoaked
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.flins import actions as flins

FLINS = 10000120
XINGQIU = 10000025
SOURCE = 'weapon:bloodsoakedruins'


def request(refinement=1):
    return ActionRequest(action=flins.cast_burst(), party=[
        PartyMember(character=load_character('flins'), weapon=load_weapon('bloodsoakedruins', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def state(r):
    return r.equipment_states.get(FLINS, EquipmentState()).effect(SOURCE)


def bonus(r):
    damage = ReactionDamageRequest(reaction=Reaction.LUNAR_CHARGED, element='electro', contributors=[
        ReactionContributor(source_id=FLINS), ReactionContributor(source_id=XINGQIU)])
    mods = prepare_reaction_damage(r, damage).result.contributions
    return {c.source_id: c.modifiers.get('damage_bonus', 0) for c in mods}


def lunar(r, source='flins'):
    result = record_combat_events(r, [ReactionEvent(source_id=source, reaction=Reaction.LUNAR_CHARGED,
                                                    elements=['hydro', 'electro'])])
    return apply_action_result(r, result), result


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:bloodsoakedruins').identity == 13516
    for refinement in range(1, 6):
        load_weapon('bloodsoakedruins', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_burst_window_raises_holder_lunar_charged(refinement):
    r = request(refinement)
    base = bonus(r)
    r = r.model_copy(deep=True, update={'caster_index': 0, 'active_index': 0})
    r = apply_action_result(r, calculate_action(r))
    assert state(r).burst_active
    after = bonus(r)
    assert after[FLINS] - base[FLINS] == pytest.approx((24 + 12 * refinement) / 100)
    assert after[XINGQIU] == base[XINGQIU]
    assert bonus(expire_bloodsoaked(r, 'flins', 'burst'))[FLINS] == pytest.approx(base[FLINS])


@pytest.mark.parametrize('refinement', [1, 5])
def test_requiem_crit_damage_and_energy_interval(refinement):
    r, result = lunar(request(refinement))
    crit = [b for b in collect_member_buffs(r, 0) if b.name.endswith('荒落的挽歌')]
    assert crit[0].crit_damage == pytest.approx((21 + 7 * refinement) / 100)
    assert [e.amount for e in result.energy_events if e.reason == '荒落的挽歌'] == [11 + refinement]
    r, again = lunar(r)
    assert not [e for e in again.energy_events if e.reason == '荒落的挽歌']
    assert not state(r).ready and state(expire_bloodsoaked(r, 'flins', 'icd')).ready
    assert not state(expire_bloodsoaked(r, 'flins', 'requiem')).requiem_active


def test_other_members_lunar_charged_does_not_trigger():
    r, result = lunar(request(), source='xingqiu')
    assert not state(r).requiem_active and not result.energy_events


def test_battle_requiem_and_burst_window_expire():
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('flins'), weapon=load_weapon('bloodsoakedruins')),
               PartyMember(character=load_character('ineffa')), PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='burst'), Wait(frames=300)])], log_mode='full'))
    assert battle.completed, battle.error
    expiries = [e.frame for e in battle.logs if e.kind == 'state_expire' and e.details['key'] == 'bloodsoaked.burst']
    assert expiries == [210]
