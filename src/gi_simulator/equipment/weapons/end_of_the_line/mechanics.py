"""竭泽：前台施放战技触发「沿洄」，攻击命中造成物理范围伤害（至多 3 次，2 秒间隔，12 秒冷却）。"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    DMG_ICD_KEY,
    DMG_ICD_SECONDS,
    EFFECT_ICD_KEY,
    EFFECT_ICD_SECONDS,
    EFFECT_SECONDS,
    EFFECT_WINDOW_KEY,
    KEY,
    MAX_PROCS,
    PASSIVE_NAME,
    PROC_EVENT_KEY,
    SOURCE,
)


def flowrider_proc_damage(weapon):
    """「沿洄」单次物理范围伤害：武器伤害、无元素附着。"""
    meta, _, _, (damage_from_attack,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def on_skill_cast(context, request):
    if context.off_field or cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.effect_icd_ready:
        observe(SOURCE, 'cast', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={
        'active': True,
        'effect_icd_ready': False,
        'dmg_icd_ready': True,
        'proc_count': 0,
    })
    explain(SOURCE, 'cast', owner_id=identity, duration=EFFECT_SECONDS, cooldown=EFFECT_ICD_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=EFFECT_WINDOW_KEY, operation='refresh', duration=EFFECT_SECONDS),
            StateEvent(source_id=identity, key=EFFECT_ICD_KEY, operation='refresh', duration=EFFECT_ICD_SECONDS),
            StateEvent(source_id=identity, key=DMG_ICD_KEY, operation='clear'),
        ],
    )


def trigger_flowrider(context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'proc', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.active:
        observe(SOURCE, 'proc', owner_id=identity, reason='effect_inactive')
        return EquipmentEffects()
    if not state.dmg_icd_ready:
        observe(SOURCE, 'proc', owner_id=identity, reason='dmg_icd_not_ready')
        return EquipmentEffects()

    new_count = state.proc_count + 1
    events = [StateEvent(source_id=identity, key=PROC_EVENT_KEY, operation='activate')]
    if new_count >= MAX_PROCS:
        new_state = state.model_copy(update={'active': False, 'proc_count': new_count})
        events.append(StateEvent(source_id=identity, key=EFFECT_WINDOW_KEY, operation='clear'))
    else:
        new_state = state.model_copy(update={'dmg_icd_ready': False, 'proc_count': new_count})
        events.append(StateEvent(source_id=identity, key=DMG_ICD_KEY, operation='refresh', duration=DMG_ICD_SECONDS))

    explain(SOURCE, 'proc', owner_id=identity, proc_count=new_count)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=events,
    )


def expire_in_place(state, key):
    if key == EFFECT_WINDOW_KEY:
        state.active = False
    elif key == EFFECT_ICD_KEY:
        state.effect_icd_ready = True
    elif key == DMG_ICD_KEY:
        state.dmg_icd_ready = True
    else:
        raise ValueError(f'Unknown End of the Line window: {key}')


def expire_endoftheline(request, source_id, window='effect', *, explanation=None):
    """显式接口：``window`` 为 'effect'、'effect_icd' 或 'dmg_icd'；返回新请求。"""
    key = {
        'effect': EFFECT_WINDOW_KEY,
        'effect_icd': EFFECT_ICD_KEY,
        'dmg_icd': DMG_ICD_KEY,
    }.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='End of the Line', explanation=explanation, window=window,
    )


class EndOfTheLine(EquipmentEffect):
    def on_cast(self, context, request):
        return on_skill_cast(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        if not hit_context.hit:
            observe(SOURCE, 'proc', owner_id=context.character.id, reason='hit_missed')
            return EquipmentEffects()
        return trigger_flowrider(context)

    def on_reaction_damage(self, context, request, event):
        if event.source_id != context.character.id:
            return EquipmentEffects()
        return trigger_flowrider(context)
