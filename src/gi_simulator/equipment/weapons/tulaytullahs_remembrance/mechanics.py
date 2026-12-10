"""图莱杜拉的回忆：战技开启与重置、普攻命中叠层、退场清空与到期；攻速与每秒叠层见 battle.py。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    HIT_ICD_FRAMES,
    HIT_STACKS,
    ICD_KEY,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    WINDOW_DURATION,
    WINDOW_KEY,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active or state.stacks <= 0:
        return []
    meta, _, _, (_, per_second, _, max_bonus) = resolve_weapon_properties(context.weapon)
    bonus = min(max_bonus, per_second * state.stacks)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
            damage_bonus=bonus,
            damage_types=['normal'],
        ),
        SOURCE,
        'normal_damage',
        owner_id=context.character.id,
    )]


def activate_on_skill(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None or context.off_field:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True, 'stacks': 0})
    explain(SOURCE, 'skill', owner_id=identity, duration=WINDOW_DURATION, stacks=0)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION)],
    )


def gain_on_normal_hit(context, request, skill, result, hit_context):
    if not hit_context.hit or skill.damage_type != 'normal':
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.active or not state.ready:
        return EquipmentEffects()
    identity = context.character.id
    new_stacks = min(MAX_STACKS, state.stacks + HIT_STACKS)
    new_state = state.model_copy(update={'stacks': new_stacks, 'ready': False})
    explain(SOURCE, 'hit', owner_id=identity, stacks=new_stacks)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=HIT_ICD_FRAMES / 60)],
    )


def clear_on_leave(context, *, entering):
    if entering:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.active and state.stacks == 0:
        return EquipmentEffects()
    identity = context.character.id
    new_state = state.model_copy(update={'active': False, 'stacks': 0})
    explain(SOURCE, 'switch', owner_id=identity, stacks=0)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new_state)])


def expire_in_place(state, window_key):
    if window_key == WINDOW_KEY:
        state.active = False
        state.stacks = 0
    elif window_key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f"Unknown Tulaytullah's Remembrance window: {window_key}")


def expire_tulaytullahs_remembrance(request, source_id, window='window', *, explanation=None):
    """显式接口：``window`` 为 'window'（14 秒结束）或 'icd'（0.3 秒间隔结束）；返回新请求。"""
    window_key = {'window': WINDOW_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request,
        source_id,
        SOURCE,
        KEY,
        lambda s: expire_in_place(s, window_key),
        label="Tulaytullah's Remembrance",
        explanation=explanation,
        window=window,
    )


class TulaytullahsRemembrance(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return activate_on_skill(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_on_normal_hit(context, request, skill, result, hit_context)

    def on_switch(self, context, *, entering):
        return clear_on_leave(context, entering=entering)
