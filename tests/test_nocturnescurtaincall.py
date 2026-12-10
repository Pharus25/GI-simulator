"""帷间夜曲：精炼参数、常驻生命值、丰饶海的神酒（反应与伤害触发）、回能限频、月曜暴伤与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.engine.reaction_runtime import prepare_reaction_damage
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.nocturnes_curtain_call.definition import MECHANISMS
from gi_simulator.equipment.weapons.nocturnes_curtain_call.mechanics import expire_nocturnes
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.columbina import actions as columbina

COLUMBINA = 10000125
XINGQIU = 10000025
SOURCE = 'weapon:nocturnescurtaincall'


def request(refinement=1):
    return ActionRequest(action=columbina.cast_skill(), party=[
        PartyMember(character=load_character('columbina'),
                    weapon=load_weapon('nocturnescurtaincall', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def state(r):
    return r.equipment_states.get(COLUMBINA, EquipmentState()).effect(SOURCE)


def react(r, source='columbina', reaction=Reaction.LUNAR_BLOOM, elements=('hydro', 'dendro')):
    result = record_combat_events(r, [ReactionEvent(source_id=source, reaction=reaction, elements=list(elements))])
    return apply_action_result(r, result), result


def names(r):
    return {b.name: b for b in collect_member_buffs(r, 0)}


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:nocturnescurtaincall').identity == 14522
    for refinement in range(1, 6):
        load_weapon('nocturnescurtaincall', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', [1, 5])
def test_wine_from_lunar_reaction(refinement):
    r = request(refinement)
    assert names(r)['帷间夜曲'].hp_percent == pytest.approx((8 + 2 * refinement) / 100)
    r, result = react(r)
    assert names(r)['帷间夜曲·丰饶海的神酒'].hp_percent == pytest.approx((12 + 2 * refinement) / 100)
    assert [e.amount for e in result.energy_events if e.reason == '丰饶海的神酒'] == [13 + refinement]
    r, again = react(r, reaction=Reaction.LUNAR_CHARGED, elements=('hydro', 'electro'))
    assert not [e for e in again.energy_events if e.reason == '丰饶海的神酒'] and state(r).wine_active
    damage = ReactionDamageRequest(reaction=Reaction.LUNAR_CHARGED, element='electro', contributors=[
        ReactionContributor(source_id=COLUMBINA), ReactionContributor(source_id=XINGQIU)])
    crit = {c.source_id: c.modifiers.get('crit_damage', 0) for c in prepare_reaction_damage(r, damage).result.contributions}
    assert crit[COLUMBINA] == pytest.approx((40 + 20 * refinement) / 100) and crit[XINGQIU] == 0
    assert not state(expire_nocturnes(r, 'columbina', 'wine')).wine_active
    assert state(expire_nocturnes(r, 'columbina', 'icd')).ready


def test_other_members_reactions_do_not_trigger():
    r, result = react(request(), source='xingqiu')
    assert not state(r).wine_active and not result.energy_events


def test_battle_lunar_damage_triggers_wine():
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('columbina'), constellation=1,
                           weapon=load_weapon('nocturnescurtaincall')),
               PartyMember(character=load_character('ineffa'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=200)])], log_mode='full'))
    assert battle.completed, battle.error
    # 一命：战技立即触发引力干涉（直接月感电，第 64 帧），伤害触发神酒。
    wine = [e for e in battle.logs if e.kind == 'state' and e.details.get('key') == 'nocturnes.wine']
    assert wine and wine[0].frame == 21 + 43
