"""王下近侍：前台施放战技/爆发获得精通「森林教诲」，12 秒到期或切人移除时造成物理伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_SECONDS,
    BUFF_WINDOW_KEY,
    EFFECT_NAME,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    PASSIVE_NAME,
    PROC_EVENT_KEY,
    SOURCE,
)


def teach_proc_damage(weapon):
    """「森林教诲」结束或被移除时的物理伤害：武器伤害、无元素附着。"""
    meta, _, _, (_, damage_from_attack) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (em_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{EFFECT_NAME}', elemental_mastery=em_bonus),
        SOURCE, 'teachings', owner_id=context.character.id,
    )]


def on_skill_or_burst_cast(context, request):
    if context.off_field or cast_kind(request) not in ('skill', 'burst') or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        observe(SOURCE, 'teachings', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'active': True, 'icd_ready': False})
    explain(SOURCE, 'teachings', owner_id=identity, duration=BUFF_SECONDS, cooldown=ICD_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=BUFF_WINDOW_KEY, operation='refresh', duration=BUFF_SECONDS),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
        ],
    )


def remove_on_transition(context, request, next_active_index):
    identity = context.character.id
    if request.party[next_active_index].character.id == identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.active:
        return EquipmentEffects()
    new_state = state.model_copy(update={'active': False})
    explain(SOURCE, 'proc', owner_id=identity, reason='switch')
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=BUFF_WINDOW_KEY, operation='clear'),
            StateEvent(source_id=identity, key=PROC_EVENT_KEY, operation='activate'),
        ],
    )


def expire_in_place(state, key):
    if key == BUFF_WINDOW_KEY:
        state.active = False
    elif key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Kings Squire window: {key}')


def expire_kings_squire(request, source_id, window='teachings', *, explanation=None):
    """显式接口：``window`` 为 'teachings' 或 'icd'；返回新请求。"""
    key = {'teachings': BUFF_WINDOW_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Kings Squire', explanation=explanation, window=window,
    )


class KingsSquire(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_or_burst_cast(context, request)

    def on_transition(self, context, request, next_active_index):
        return remove_on_transition(context, request, next_active_index)
