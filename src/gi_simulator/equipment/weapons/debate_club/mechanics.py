"""以理服人：施放战技开启 15 秒效果并清冷却，普攻/重击命中触发物理范围伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    COOLDOWN,
    DURATION,
    EFFECT_KEY,
    ICD_KEY,
    KEY,
    PASSIVE_NAME,
    PROC_KEY,
    SOURCE,
)


def proc_damage(weapon):
    """一次有话直说物理伤害：60%～120% 攻击力，武器伤害、无元素附着。"""
    meta, _, _, (damage_from_attack,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def activate_on_skill(context, request):
    if context.off_field or cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True, 'ready': True})
    explain(SOURCE, 'activate', owner_id=identity, duration=DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=EFFECT_KEY, operation='refresh', duration=DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='clear'),
        ],
    )


def trigger_proc(context, request, skill, result, hit_context):
    if skill.damage_type not in ('normal', 'charged'):
        return EquipmentEffects()
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'proc', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'proc', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.active:
        observe(SOURCE, 'proc', owner_id=identity, reason='effect_inactive')
        return EquipmentEffects()
    if not state.ready:
        observe(SOURCE, 'proc', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()
    _, _, _, (damage_from_attack,) = resolve_weapon_properties(context.weapon)
    new_state = state.model_copy(update={'ready': False})
    explain(SOURCE, 'proc', owner_id=identity, multiplier=damage_from_attack, cooldown=COOLDOWN)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='activate', duration=COOLDOWN),
            StateEvent(source_id=identity, key=PROC_KEY, operation='activate'),
        ],
    )


def expire_in_place(state, key):
    if key == EFFECT_KEY:
        state.active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Debate Club window: {key}')


def expire_debate_club(request, source_id, window='effect', *, explanation=None):
    """显式接口：``window`` 为 'effect' 或 'icd'；返回新请求。"""
    key = {'effect': EFFECT_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Debate Club', explanation=explanation, window=window,
    )


class DebateClub(EquipmentEffect):
    def on_cast(self, context, request):
        return activate_on_skill(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_proc(context, request, skill, result, hit_context)
