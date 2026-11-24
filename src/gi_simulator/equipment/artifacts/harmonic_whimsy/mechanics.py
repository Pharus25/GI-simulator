"""谐律异想断章：生命之契变化叠加伤害提升；二件套由 ARTIFACT_RULES 收集。

描述未说明各层是否独立计时；按 gcsim：各层共用 6 秒并在叠层时刷新，到期后层数清零；数值未变化的结算不叠层。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, KEY, DAMAGE_BONUS, DURATION, MAX_STACKS

STACK_KEY = f'{KEY}.stacks'


def four_pieces(context):
    return context.artifacts is not None and context.artifacts.sets.get(KEY, 0) >= 4


def collect_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks or not four_pieces(context):
        return []
    return [collected(Buff(name=f'谐律异想断章·{stacks}层', damage_bonus=DAMAGE_BONUS * stacks), SOURCE, 'stacks',
                      owner_id=context.character.id)]


def on_health_events(context, request, events):
    identity = context.character.id
    changes = [e for e in events if e.target_id == identity and e.bond_after != e.bond_before]
    if not changes or not four_pieces(context):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    stacks = min(MAX_STACKS, state.stacks + len(changes))
    explain(SOURCE, 'stacks', owner_id=identity, stacks=stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'stacks': stacks}))],
                            state_events=[StateEvent(source_id=identity, key=STACK_KEY, operation='refresh',
                                                     duration=DURATION)])


def expire_in_place(state, key):
    if key != STACK_KEY:
        raise ValueError(f'Unknown Fragment of Harmonic Whimsy window: {key}')
    state.stacks = 0


class HarmonicWhimsy(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_health_events(self, context, request, events):
        return on_health_events(context, request, events)
