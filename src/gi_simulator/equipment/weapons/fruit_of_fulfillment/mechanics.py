"""盈满之实：任意反应（含后台）叠层，每层加精通减攻击，6 秒未触发逐层消退。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ATK_LOSS_PERCENT_PER_STACK,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    STACK_LOSS_KEY,
    STACK_LOSS_SECONDS,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if state.stacks <= 0:
        return []
    meta, _, _, (em_per_stack,) = resolve_weapon_properties(context.weapon)
    return [
        collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
                elemental_mastery=em_per_stack * state.stacks,
                attack_percent=ATK_LOSS_PERCENT_PER_STACK * state.stacks,
            ),
            SOURCE,
            'stacks',
            owner_id=context.character.id,
        )
    ]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.icd_active:
        observe(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='icd_active')
        return EquipmentEffects()

    stacks = min(MAX_STACKS, state.stacks + 1)
    new_state = state.model_copy(update={'stacks': stacks, 'icd_active': True})
    explain(SOURCE, 'stacks', owner_id=identity, reaction=event.reaction.value, stacks=stacks)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='activate', duration=ICD_SECONDS),
            StateEvent(source_id=identity, key=STACK_LOSS_KEY, operation='refresh', duration=STACK_LOSS_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.icd_active = False
    elif key == STACK_LOSS_KEY:
        state.stacks = max(0, state.stacks - 1)
    else:
        raise ValueError(f'Unknown Fruit of Fulfillment window: {key}')


def expire_fruit_of_fulfillment(request, source_id, key=STACK_LOSS_KEY, *, explanation=None):
    """显式接口：间隔结束或 6 秒失去 1 层；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Fruit of Fulfillment', explanation=explanation,
    )


class FruitOfFulfillment(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
