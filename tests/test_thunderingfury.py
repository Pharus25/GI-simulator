"""如雷的盛怒：二件套雷伤、四件套反应修正与按帧战斗的战技冷却缩减。"""
import pytest
from enka.enums.gi import Element

from gi_simulator import (ActionCommand, ActionRequest, BattleRequest, PartyMember, Rotation, Swap, Wait,
                          artifacts_from_stats, calculate_action, load_character, simulate_battle)
from gi_simulator.engine.member_stats import resolve_member_snapshot
from gi_simulator.engine.reactions import additive_base_damage
from gi_simulator.equipment.artifacts.thundering_fury.definition import MECHANISMS
from gi_simulator.extensions.registry import equipment_registration, resolve
from gi_simulator.models.enums import Reaction
from gi_simulator.skills.fischl import actions as fs


def build(count=4):
    return artifacts_from_stats(main_stats=dict(sands='attack_percent', goblet='electro_damage_bonus',
                                                circlet='crit_rate'), substats={}, sets={'thunderingfury': count})


def request(count=4):
    return ActionRequest(action=fs.cast_normal(1), party=[
        PartyMember(character=load_character('fischl'), artifacts=build(count))])


def test_registration_and_mechanisms():
    assert equipment_registration('artifact:thunderingfury').identity == 15005
    for mechanism in MECHANISMS:
        assert resolve(mechanism['implementation'])


def test_two_and_four_pieces():
    two = resolve_member_snapshot(request(2), 0).buffs
    assert any(b.elemental_damage_bonus.get(Element.ELECTRO) == pytest.approx(.15) for b in two)
    assert not any(b.reaction_modifiers for b in two)
    four = [b for b in resolve_member_snapshot(request(4), 0).buffs if b.reaction_modifiers]
    mods = {m.name: (m.reactions, m.damage_bonus) for b in four for m in b.reaction_modifiers}
    assert mods['如雷的盛怒·剧变反应'] == ({Reaction.OVERLOADED, Reaction.ELECTRO_CHARGED, Reaction.SUPERCONDUCT,
                                         Reaction.HYPERBLOOM}, pytest.approx(.4))
    assert mods['如雷的盛怒·超激化'][1] == pytest.approx(.2)


def test_aggravate_bonus_enters_additive_damage():
    r = request(4).model_copy(update={'action': fs.cast_oz_tick(), 'reaction': Reaction.AGGRAVATE})
    level = load_character('fischl').level
    additive = calculate_action(r).damages[0].breakdown.additive_reaction_damage
    assert additive == pytest.approx(additive_base_damage(Reaction.AGGRAVATE, level, 0, .2))


def test_battle_reactions_reduce_skill_cooldown():
    out = simulate_battle(BattleRequest(
        party=[PartyMember(character=load_character('fischl'), artifacts=build()),
               PartyMember(character=load_character('nahida'))],
        rotations=[Rotation(steps=[Swap(actor='nahida'), ActionCommand(action='skill'), Swap(actor='fischl'),
                                   ActionCommand(action='skill'), *[ActionCommand(action='charged_attack')
                                                                    for _ in range(3)], Wait(frames=30)])],
        log_mode='full'))
    assert out.completed, out.error
    cast = next(e.frame for e in out.logs if e.kind == 'action_start' and e.details['action'] == 'skill'
                and e.actor == 10000031)
    ready = out.final_state['cooldowns']['10000031.skill']
    assert ready < cast + 1518  # 原激化 / 超激化缩短了冷却
