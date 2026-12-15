"""吃虎鱼刀：在场攻击命中概率物理伤害与冷却。"""
from enka.enums.gi import Element
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Skill
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import StateEvent
from ...explanation import explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    COOLDOWN_KEY,
    KEY,
    PASSIVE_NAME,
    PROBABILITY_PERCENT,
    PROC_EVENT_KEY,
    REROLL_KEY,
    SOURCE,
)

NON_ENEMY_REACTIONS = frozenset({Reaction.HYPERBLOOM, Reaction.BURGEON})


def fillet_proc_damage(weapon):
    """一次「决」物理伤害：240%～400% 攻击力，不属于普攻/重击/战技/爆发。"""
    meta, _, _, (damage_from_attack, _) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def trigger_proc(context, source_inputs, *, hit=False, damage=1.0, reaction=False):
    identity = context.character.id
    if context.off_field:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return EquipmentEffects()
    _, _, _, (damage_from_attack, cooldown_seconds) = resolve_weapon_properties(context.weapon)
    rerolls = []
    if not context.weapon.always_proc:
        if reaction and state.reaction_roll is not None:
            # 按帧战斗：反应伤害没有逐段输入，用预抽的判定结果，并请 battle.py 为下一次重抽。
            proc = state.reaction_roll
            rerolls = [StateEvent(source_id=identity, key=REROLL_KEY, operation='activate')]
        else:
            inp = equipment_input(source_inputs, identity, SOURCE, hit=hit)
            if inp is None or inp.proc is None:
                raise ValueError('Fillet Blade requires an explicit probability outcome')
            proc = inp.proc
        if proc is False:
            explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='probability_failed')
            return EquipmentEffects(state_events=rerolls)
    if damage <= 0:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='zero_damage')
        return EquipmentEffects(state_events=rerolls)
    new_state = state.model_copy(update={'icd_ready': False})
    explain(
        SOURCE, 'proc', owner_id=identity,
        multiplier=damage_from_attack, cooldown=cooldown_seconds, probability=PROBABILITY_PERCENT / 100,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='refresh', duration=cooldown_seconds),
            StateEvent(source_id=identity, key=PROC_EVENT_KEY, operation='activate'),
            *rerolls,
        ],
    )


def expire_in_place(state, key):
    if key == COOLDOWN_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Fillet Blade window: {key}')


def expire_fillet_blade(request, source_id, *, explanation=None):
    """显式接口：冷却结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, COOLDOWN_KEY),
        label='Fillet Blade', explanation=explanation, window='icd',
    )


class FilletBlade(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        if not hit_context.hit:
            explain(SOURCE, 'proc', owner_id=context.character.id, triggered=False, reason='hit_missed')
            return EquipmentEffects()
        return trigger_proc(context, hit_context, hit=True, damage=result.expected)

    def on_reaction_damage(self, context, request, event):
        if event.source_id != context.character.id:
            return EquipmentEffects()
        if event.result.breakdown.reaction in NON_ENEMY_REACTIONS:
            return EquipmentEffects()
        return trigger_proc(context, request, hit=False, damage=event.result.expected, reaction=True)
