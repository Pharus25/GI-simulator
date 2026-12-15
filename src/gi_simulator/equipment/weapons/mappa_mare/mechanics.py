"""万国诸海图谱：在场触发反应叠层，提供火水冰雷风岩草全元素伤害加成。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_KEY, BUFF_SECONDS, KEY, MAX_STACKS, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active or state.stacks <= 0:
        return []
    meta, _, _, (per_stack,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
            all_elemental_damage_bonus=per_stack * state.stacks,
        ),
        SOURCE, 'stacks', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    base_stacks = state.stacks if state.active else 0
    stacks = min(MAX_STACKS, base_stacks + 1)
    new_state = state.model_copy(update={'stacks': stacks, 'active': True})
    explain(SOURCE, 'stacks', owner_id=identity, reaction=event.reaction.value, stacks=stacks, duration=BUFF_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
    )


def expire_in_place(state, key=BUFF_KEY):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Mappa Mare window: {key}')
    state.active = False
    state.stacks = 0


def expire_mappa_mare(request, source_id, *, explanation=None):
    """显式接口：10 秒全元素伤害加成到期；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Mappa Mare', explanation=explanation,
    )


class MappaMare(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
