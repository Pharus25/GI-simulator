"""花海甘露之光：战技与爆发增伤，受伤后叠层；二件套由 ARTIFACT_RULES 收集。

本模拟默认不受伤害；只有调用方提供原因为 damage 的生命变化（如 ``incoming_damage``）时才叠层。
"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from .definition import SOURCE, BASE_BONUS, STACK_RATIO, MAX_STACKS, STACK_DURATION


def slot_key(slot):
    return f'vourukashasglow.stack{slot}'


def collect_buffs(context):
    stacks = sum(context.state.effect(SOURCE).slots)
    bonus = BASE_BONUS * (1 + stacks * STACK_RATIO / 100)
    return [collected(Buff(name='花海甘露之光', damage_bonus=bonus, damage_types=['skill', 'burst']), SOURCE, 'bonus',
                      owner_id=context.character.id)]


def on_health_events(context, request, events):
    identity = context.character.id
    hits = [e for e in events if e.target_id == identity and e.reason == 'damage' and e.after < e.before]
    if not hits:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    slots, slot = list(state.slots), state.next_slot
    events_out = []
    for _ in hits[:MAX_STACKS]:
        slots[slot] = True
        events_out.append(StateEvent(source_id=identity, key=slot_key(slot), operation='refresh', duration=STACK_DURATION))
        slot = (slot + 1) % MAX_STACKS
    explain(SOURCE, 'stacks', owner_id=identity, stacks=sum(slots))
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'slots': slots,
                                                                                                  'next_slot': slot}))],
                            state_events=events_out)


def expire_in_place(state, key):
    slot = int(key.removeprefix('vourukashasglow.stack'))
    slots = list(state.slots)
    slots[slot] = False
    state.slots = slots


class VourukashasGlow(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_buffs(context)

    def on_health_events(self, context, request, events):
        return on_health_events(context, request, events)
