"""试作星镰：在场施放元素战技后叠加普攻与重击伤害加成，刷新全部层数持续时间。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import DURATION_SECONDS, KEY, MAX_STACKS, PASSIVE_NAME, SOURCE, WINDOW_KEY


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.stacks:
        return []
    meta, _, _, (bonus_per_stack,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
            damage_bonus=bonus_per_stack * state.stacks,
            damage_types=['normal', 'charged'],
        ),
        SOURCE,
        'damage_bonus',
        owner_id=context.character.id,
    )]


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    if request.party[request.active_index].character.id != identity:
        explain(SOURCE, 'damage_bonus', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_stacks = min(MAX_STACKS, state.stacks + 1)
    new_state = state.model_copy(update={'stacks': new_stacks})
    explain(SOURCE, 'damage_bonus', owner_id=identity, stacks=new_stacks, duration=DURATION_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(
            source_id=identity,
            key=WINDOW_KEY,
            operation='refresh',
            duration=DURATION_SECONDS,
        )],
    )


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Prototype Starglitter window: {key}')
    state.stacks = 0


def expire_prototype_starglitter(request, source_id, *, explanation=None):
    """显式接口：12 秒持续时间结束，层数清零；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, WINDOW_KEY),
        label='Prototype Starglitter', explanation=explanation, window=WINDOW_KEY,
    )


class PrototypeStarglitter(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)
