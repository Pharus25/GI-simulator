"""冲浪时光：生命值上限、施放战技后的「炽夏」层数；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, STACK_NAME, DURATION, INTERVAL, STACK_INTERVAL, MAX_STACKS, OVERFLOW_STACKS,
                         OVERFLOW_DURATION)

WINDOW_KEY = 'surfsup.window'
ICD_KEY = 'surfsup.icd'
LOSE_KEY = 'surfsup.lose'
GAIN_KEY = 'surfsup.gain'
OVERFLOW_KEY = 'surfsup.overflow'
KEYS = (WINDOW_KEY, ICD_KEY, LOSE_KEY, GAIN_KEY, OVERFLOW_KEY)


def collect_passive_buffs(context):
    meta, _, _, (hp, per_stack) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = [collected(Buff(name=meta['name'], hp_percent=hp), SOURCE, 'hp', owner_id=owner)]
    state = context.state.effect(SOURCE)
    stacks = min(state.stacks, MAX_STACKS)
    if state.active and stacks:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{STACK_NAME}', damage_bonus=per_stack * stacks,
                                    damage_types=['normal']), SOURCE, 'window', owner_id=owner))
    return buffs


def _refresh(identity, key, duration):
    return StateEvent(source_id=identity, key=key, operation='refresh', duration=duration)


def _holder_active(context, request):
    return request.party[request.active_index].character.id == context.character.id


def on_cast(context, request):
    """装备者在场施放元素战技：15 秒一次，14 秒内获得 4 层炽夏。"""
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if cast_kind(request) != 'skill' or not state.ready:
        return EquipmentEffects()
    if not _holder_active(context, request):
        explain(SOURCE, 'window', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    explain(SOURCE, 'window', owner_id=identity, stacks=MAX_STACKS, duration=DURATION)
    new = state.model_copy(update={'active': True, 'stacks': MAX_STACKS, 'ready': False})
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[_refresh(identity, WINDOW_KEY, DURATION), _refresh(identity, ICD_KEY, INTERVAL)])


def on_hit(context, request, skill, result, hit_context):
    """持续期间装备者在场普通攻击命中：移除 1 层（1.5 秒一次）。"""
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if (not hit_context.hit or skill.damage_type != 'normal' or not state.active or not state.lose_ready
            or not _holder_active(context, request)):
        return EquipmentEffects()
    stacks = max(0, state.stacks - 1)
    explain(SOURCE, 'lose', owner_id=identity, stacks=stacks)
    new = state.model_copy(update={'stacks': stacks, 'lose_ready': False})
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)],
                            state_events=[_refresh(identity, LOSE_KEY, STACK_INTERVAL)])


def on_vaporize(context, request, event):
    """持续期间装备者在场触发蒸发：增加 1 层（1.5 秒一次）；达到溢出层时 0.5 秒后回到 4 层。"""
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if (not isinstance(event, ReactionEvent) or event.source_id != identity or event.reaction.value != 'vaporize'
            or not state.active or not state.gain_ready or not _holder_active(context, request)):
        return EquipmentEffects()
    stacks = min(OVERFLOW_STACKS, state.stacks + 1)
    explain(SOURCE, 'gain', owner_id=identity, stacks=min(stacks, MAX_STACKS))
    new = state.model_copy(update={'stacks': stacks, 'gain_ready': False})
    events = [_refresh(identity, GAIN_KEY, STACK_INTERVAL)]
    if stacks == OVERFLOW_STACKS:
        events.append(_refresh(identity, OVERFLOW_KEY, OVERFLOW_DURATION))
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=events)


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.active, state.stacks = False, 0
    elif key == ICD_KEY:
        state.ready = True
    elif key == LOSE_KEY:
        state.lose_ready = True
    elif key == GAIN_KEY:
        state.gain_ready = True
    elif key == OVERFLOW_KEY:
        state.stacks = min(state.stacks, MAX_STACKS)
    else:
        raise ValueError(f"Unknown Surf's Up window: {key}")


class SurfsUp(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_cast(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_hit(context, request, skill, result, hit_context)

    def on_event(self, context, request, event):
        return on_vaporize(context, request, event)
