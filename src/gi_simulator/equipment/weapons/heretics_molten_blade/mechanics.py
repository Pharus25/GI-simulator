"""熔猎异端之刃：在场施放元素战技获得攻击力加成 14 秒（14 秒限频），退场移除。"""
import math
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_DURATION,
    BUFF_NAME,
    COOLDOWN,
    ICD_KEY,
    KEY,
    MAX_DISTANCE,
    SOURCE,
    WINDOW_KEY,
)


def interpolated_attack_bonus(min_bonus, max_bonus, distance):
    ratio = min(max(distance, 0.0) / MAX_DISTANCE, 1.0)
    return min_bonus + (max_bonus - min_bonus) * ratio


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (min_bonus, max_bonus) = resolve_weapon_properties(context.weapon)
    atk_percent = interpolated_attack_bonus(min_bonus, max_bonus, state.distance)
    return [
        collected(
            Buff(name=f'{meta["name"]}·{BUFF_NAME}', attack_percent=atk_percent),
            SOURCE,
            'skill_atk',
            owner_id=context.character.id,
        )
    ]


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if request.active_index != index:
        observe(SOURCE, 'skill_atk', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'skill_atk', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'active': True, 'ready': False, 'distance': 0.0})
    explain(SOURCE, 'skill_atk', owner_id=identity, duration=BUFF_DURATION, cooldown=COOLDOWN)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=BUFF_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=COOLDOWN),
        ],
    )


def clear_on_leave(context, *, entering):
    if entering:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.active:
        return EquipmentEffects()
    identity = context.character.id
    new_state = state.model_copy(update={'active': False, 'distance': 0.0})
    explain(SOURCE, 'switch_clear', owner_id=identity)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='clear')],
    )


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.active = False
        state.distance = 0.0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Heretics Molten Blade window: {key}')


def record_heretics_distance(request, source_id, distance, *, explanation=None):
    """显式接口：把「上一秒移动距离」（米）写进状态，供下次读取面板时重算攻击力加成；返回新请求。"""
    if isinstance(distance, bool) or not isinstance(distance, (int, float)) or not math.isfinite(distance) or distance < 0:
        raise ValueError(f'distance must be a finite non-negative number, got {distance!r}')
    value = float(distance)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: setattr(s, 'distance', value),
        label="Heretic's Molten Blade", explanation=explanation, window='distance',
    )


def expire_heretics_molten_blade(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'window'（14 秒增益结束）或 'icd'（14 秒限频结束）；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label="Heretic's Molten Blade", explanation=explanation, window=window,
    )


class HereticsMoltenBlade(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)

    def on_switch(self, context, *, entering):
        return clear_on_leave(context, entering=entering)
