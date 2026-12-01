"""朏魄含光：精炼参数、防御力提升、战技后月结晶增伤、到期与按帧战斗。"""
import pytest

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          apply_action_result, calculate_action, load_character, load_weapon, simulate_battle)
from gi_simulator.engine.member_stats import collect_member_buffs
from gi_simulator.engine.reaction_runtime import prepare_reaction_damage
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.equipment.weapons.lightbearing_moonshard.definition import MECHANISMS
from gi_simulator.equipment.weapons.lightbearing_moonshard.mechanics import expire_moonshard
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest
from gi_simulator.skills.zibai import actions as zibai

ZIBAI = 10000126
ILLUGA = 10000127
SOURCE = 'weapon:lightbearingmoonshard'


def request(refinement=1, action=None):
    return ActionRequest(action=action or zibai.cast_skill(), party=[
        PartyMember(character=load_character('zibai'),
                    weapon=load_weapon('lightbearingmoonshard', refinement=refinement)),
        PartyMember(character=load_character('illuga'))])


def state(r):
    return r.equipment_states.get(ZIBAI, EquipmentState()).effect(SOURCE)


def bonus(r, reaction=Reaction.LUNAR_CRYSTALLIZE):
    element = 'geo' if reaction == Reaction.LUNAR_CRYSTALLIZE else 'electro'
    damage = ReactionDamageRequest(reaction=reaction, element=element, contributors=[
        ReactionContributor(source_id=ZIBAI), ReactionContributor(source_id=ILLUGA)])
    mods = prepare_reaction_damage(r, damage).result.contributions
    return {c.source_id: c.modifiers.get('damage_bonus', 0) for c in mods}


def cast(r, caster=0, active=0):
    r = r.model_copy(deep=True, update={'caster_index': caster, 'active_index': active})
    return apply_action_result(r, calculate_action(r))


def test_registration_and_mechanisms():
    assert equipment_registration('weapon:lightbearingmoonshard').identity == 11519
    for refinement in range(1, 6):
        load_weapon('lightbearingmoonshard', refinement=refinement)
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


@pytest.mark.parametrize('refinement', range(1, 6))
def test_defense_bonus(refinement):
    defense = [b for b in collect_member_buffs(request(refinement), 0) if b.name.endswith('防御力')]
    assert defense[0].defense_percent == pytest.approx((15 + 5 * refinement) / 100)


@pytest.mark.parametrize('refinement', range(1, 6))
def test_skill_window_raises_holder_lunar_crystallize(refinement):
    r = request(refinement)
    base = bonus(r)
    r = cast(r)
    assert state(r).skill_active
    after = bonus(r)
    assert after[ZIBAI] - base[ZIBAI] == pytest.approx((48 + 16 * refinement) / 100)
    assert after[ILLUGA] == base[ILLUGA]  # 只提升装备者的贡献
    assert bonus(expire_moonshard(r, 'zibai'))[ZIBAI] == pytest.approx(base[ZIBAI])


def test_other_reactions_and_non_skill_casts_do_not_trigger():
    r = cast(request())
    base = bonus(request(), Reaction.LUNAR_CHARGED)
    assert bonus(r, Reaction.LUNAR_CHARGED) == base
    assert not state(cast(request(action=zibai.cast_burst()))).skill_active


def test_battle_window_expires_after_five_seconds():
    battle = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('zibai'), weapon=load_weapon('lightbearingmoonshard')),
               PartyMember(character=load_character('illuga'))],
        rotations=[Rotation(steps=[ActionCommand(action='skill'), Wait(frames=400)])], log_mode='full'))
    assert battle.completed, battle.error
    starts = [e.frame for e in battle.logs if e.kind == 'state' and e.details.get('key') == 'moonshard.skill']
    expiries = [e.frame for e in battle.logs if e.kind == 'state_expire' and e.details['key'] == 'moonshard.skill']
    assert len(starts) == 1 and expiries == [starts[0] + 300]
