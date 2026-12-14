"""银釭：在场施放元素战技后元素精通提升 12 秒，至多 2 层，每层独立计时（0.2 秒限频）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    STACK_DURATION,
    STACK_ICD_KEY,
    STACK_INTERVAL,
    STACK_PREFIX,
)


def slot_key(slot):
    return f'{STACK_PREFIX}{slot}'


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    stacks = sum(state.slots)
    if not stacks:
        return []
    meta, _, _, (em_per_stack,) = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}×{stacks}',
                elemental_mastery=em_per_stack * stacks,
            ),
            SOURCE,
            'stack',
            owner_id=context.character.id,
        )
    ]


def gain_stack(context, request):
    """装备者在场施放元素战技时获得 1 层 12 秒元素精通加成（0.2 秒限频，至多 2 层）。"""
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if request.active_index != index:
        observe(SOURCE, 'stack', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.stack_ready:
        observe(SOURCE, 'stack', owner_id=identity, reason='cooldown_not_ready')
        return EquipmentEffects()
    slots, slot = list(state.slots), state.next_slot
    slots[slot] = True
    next_slot = (slot + 1) % MAX_STACKS
    new_state = state.model_copy(update={'slots': slots, 'next_slot': next_slot, 'stack_ready': False})
    explain(SOURCE, 'stack', owner_id=identity, slot=slot, stacks=sum(slots), duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=slot_key(slot), operation='refresh', duration=STACK_DURATION),
            StateEvent(source_id=identity, key=STACK_ICD_KEY, operation='refresh', duration=STACK_INTERVAL),
        ],
    )


def expire_in_place(state, key):
    if key == STACK_ICD_KEY:
        state.stack_ready = True
    elif key.startswith(STACK_PREFIX):
        slots = list(state.slots)
        slots[int(key.removeprefix(STACK_PREFIX))] = False
        state.slots = slots
    else:
        raise ValueError(f'Unknown Silverlight window: {key}')


def expire_silverlight(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'stack0'/'stack1' 或 'stack_icd'；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Silverlight', explanation=explanation, window=window,
    )


class Silverlight(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return gain_stack(context, request)
