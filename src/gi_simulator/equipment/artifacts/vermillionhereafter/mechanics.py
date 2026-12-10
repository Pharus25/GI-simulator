"""辰砂往生录：施放元素爆发后的潜光，生命值降低时叠层；二件套由 ARTIFACT_RULES 收集。

gcsim：``OnBurst`` 时装备者在场则层数清零并加入 16 秒增益；``OnPlayerHPDrain``（扣除量大于 0）在增益期间、0.8 秒冷却
就绪且不足 4 层时叠一层；任何切人都移除增益并清零。gcsim 的生命值降低事件不检查是谁的生命值，本项目按描述只计装备者。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import (SOURCE, BASE_ATTACK, STACK_ATTACK, MAX_STACKS, DURATION, INTERVAL, EFFECT_NAME, WINDOW_KEY,
                         ICD_KEY)
from .models import VermillionHereafterState


def collect_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    return [collected(Buff(name=f'辰砂往生录·{EFFECT_NAME}×{state.stacks}',
                           attack_percent=BASE_ATTACK + STACK_ATTACK * state.stacks),
                      SOURCE, 'bonus', owner_id=context.character.id)]


def open_window(context, request):
    identity = context.character.id
    if cast_kind(request) != 'burst' or request.followup is not None:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'window', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE).model_copy(update={'active': True, 'stacks': 0})
    explain(SOURCE, 'window', owner_id=identity, duration=DURATION)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state)], state_events=[
        StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=DURATION)])


def gain_stack(context, request, events):
    identity = context.character.id
    if not any(e.target_id == identity and e.reason in ('damage', 'drain') and e.after < e.before for e in events):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    reason = ('inactive' if not state.active else 'cooldown_not_ready' if not state.ready
              else 'max_stacks' if state.stacks >= MAX_STACKS else None)
    if reason:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason=reason)
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': state.stacks + 1, 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)])


def leave_field(context, *, entering):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if entering or not state.active:
        return EquipmentEffects()
    explain(SOURCE, 'switch', owner_id=identity)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, VermillionHereafterState(ready=state.ready))],
                            state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='clear')])


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.active, state.stacks = False, 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Vermillion Hereafter window: {key}')


class VermillionHereafter(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)

    def on_health_events(self, context, request, events):
        return gain_stack(context, request, events)

    def on_switch(self, context, *, entering):
        return leave_field(context, entering=entering)
