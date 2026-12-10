"""纺夜天镜：精炼参数、终北圣言与朔月诗篇精通、两者同时存在时的绽放类增伤、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, record_combat_events,
                          simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.engine.reaction_runtime import prepare_reaction_damage
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.nightweavers_looking_glass.definition import MECHANISMS
from gi_simulator.equipment.weapons.nightweavers_looking_glass.mechanics import expire_nightweavers
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.lauma import actions as lauma

LAUMA = 10000119
XINGQIU = 10000025
SOURCE = 'weapon:nightweaverslookingglass'


def request(refinement=1):
    return ActionRequest(action=lauma.cast_skill(), party=[
        PartyMember(character=load_character('lauma'),
                    weapon=load_weapon('nightweaverslookingglass', refinement=refinement)),
        PartyMember(character=load_character('xingqiu'))])


def state(r):
    return r.equipment_states.get(LAUMA, EquipmentState()).effect(SOURCE)


def skill(r):
    r = r.model_copy(deep=True, update={'action': lauma.cast_skill(), 'caster_index': 0, 'active_index': 0})
    return apply_action_result(r, calculate_action(r))


def lunar_bloom(r):
    result = record_combat_events(r, [ReactionEvent(source_id='xingqiu', reaction=Reaction.LUNAR_BLOOM,
                                                    elements=['hydro', 'dendro'])])
    return apply_action_result(r, result)


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:nightweaverslookingglass').identity == 14520
    for refinement in range(1, 6):
        load_weapon('nightweaverslookingglass', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', [1, 5])
def test_mastery_effects_from_skill_and_lunar_bloom(refinement):
    r = skill(request(refinement))
    assert state(r).prayer_active and not state(r).verse_active
    em = 45 + 15 * refinement
    names = {b.name: b for b in collect_member_buffs(r, 0)}
    assert names['纺夜天镜·终北圣言'].elemental_mastery == em
    r = lunar_bloom(r)
    names = {b.name: b for b in collect_member_buffs(r, 0)}
    assert names['纺夜天镜·朔月诗篇'].elemental_mastery == em


@pytest.mark.parametrize('refinement', [1, 3, 5])
def test_bloom_bonus_only_with_both_effects(refinement):
    prayer_only = skill(request(refinement))
    damage = ReactionDamageRequest(reaction=Reaction.BLOOM, element='dendro',
                                   contributors=[ReactionContributor(source_id=XINGQIU, base_damage=100)])
    def bonus(r, reaction, origin='indirect'):
        d = damage.model_copy(update={'reaction': reaction, 'origin': origin})
        return prepare_reaction_damage(r, d).result.contributions[0].modifiers.get('damage_bonus', 0)
    assert bonus(prayer_only, Reaction.BLOOM) == 0
    both = lunar_bloom(prayer_only)
    step = .3 + .1 * refinement
    assert bonus(both, Reaction.BLOOM) == pytest.approx(step * 3)
    assert bonus(both, Reaction.HYPERBLOOM) == pytest.approx(step * 2)
    assert bonus(both, Reaction.BURGEON) == pytest.approx(step * 2)
    assert bonus(both, Reaction.LUNAR_BLOOM, 'direct') == pytest.approx(step)
    assert bonus(expire_nightweavers(both, 'lauma', 'prayer'), Reaction.BLOOM) == 0


def test_battle_prayer_refreshes_from_sanctuary_and_expires():
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('lauma'), weapon=load_weapon('nightweaverslookingglass')),
               PartyMember(character=load_character('xingqiu'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Swap(actor='xingqiu'), Wait(frames=1300)])],
        log_mode='full'))
    assert battle.completed, battle.error
    expiries = [e.frame for e in battle.logs if e.kind == 'state_expire' and e.details['key'] == 'nightweavers.prayer']
    # 最后一次霜林圣域攻击（第 62 + 117×7 帧）后 4.5 秒结束；后台的圣域攻击也会刷新。
    assert expiries[-1] == 62 + 117 * 7 + 270
