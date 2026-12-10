"""逐影猎人：生命值变化叠加暴击率；二件套由 ARTIFACT_RULES 收集。

描述未说明各层是否独立计时；按 gcsim：各层共用 5 秒并在叠层时刷新，到期后层数清零，不设触发间隔。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, CRIT_RATE, DURATION, MAX_STACKS

STACK_KEY = 'marechausseehunter.stacks'


def collect_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    return [collected(Buff(name=f'逐影猎人·{stacks}层', crit_rate=CRIT_RATE * stacks), SOURCE, 'stacks',
                      owner_id=context.character.id)]


def on_health_events(context, request, events):
    identity = context.character.id
    changes = [e for e in events if e.target_id == identity and e.after != e.before]
    if not changes:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    stacks = min(MAX_STACKS, state.stacks + len(changes))
    explain(SOURCE, 'stacks', owner_id=identity, stacks=stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'stacks': stacks}))],
                            state_events=[StateEvent(source_id=identity, key=STACK_KEY, operation='refresh',
                                                     duration=DURATION)])


def expire_in_place(state, key):
    if key != STACK_KEY:
        raise ValueError(f'Unknown Marechaussee Hunter window: {key}')
    state.stacks = 0


class MarechausseeHunter(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_health_events(self, context, request, events):
        return on_health_events(context, request, events)
