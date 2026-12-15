"""缀花之翎：瞄准射击叠层重击增伤（每 0.5 秒至多 1 层，至多 6 层；离开瞄准 10 秒后移除）。"""
from gi_simulator.catalog.characters import TARTAGLIA
from gi_simulator.models import Buff, SkillAction
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    LEAVE_KEY,
    LEAVE_SECONDS,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
)


def is_aim_shoot(context, request):
    """装备者在场开始的瞄准射击（排除达达利亚近战形态重击）。"""
    if context.off_field or request.followup is not None:
        return False
    identity = context.character.id
    if identity == TARTAGLIA.character_id:
        char_state = request.character_states.get(TARTAGLIA.character_id)
        if char_state is not None and getattr(char_state, 'melee', False):
            return False
    if isinstance(request.action, SkillAction):
        key = request.action.key.split('[', 1)[0]
        return 'charged' in key or key == 'aimed_shot'
    return request.cast_type is None and getattr(request.action, 'damage_type', None) == 'charged'


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if state.stacks <= 0:
        return []
    meta, _, _, (per_stack,) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
            damage_bonus=per_stack * state.stacks,
            damage_types=['charged'],
        ),
        SOURCE, 'aim_stack', owner_id=identity,
    )]


def _schedule_leave(identity, state):
    if state.leave_src is not None:
        if not state.aiming:
            return EquipmentEffects()
        new_state = state.model_copy(update={'aiming': False})
        return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new_state)])
    new_seq = state.leave_seq + 1
    new_state = state.model_copy(update={
        'aiming': False,
        'leave_src': new_seq,
        'leave_seq': new_seq,
    })
    explain(SOURCE, 'leave_aim', owner_id=identity, delay=LEAVE_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=LEAVE_KEY, operation='refresh', duration=LEAVE_SECONDS)],
    )


def on_cast_action(context, request):
    if context.off_field or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if is_aim_shoot(context, request):
        if not state.icd_ready:
            observe(SOURCE, 'aim_stack', owner_id=identity, reason='icd_not_ready')
            if state.aiming:
                return EquipmentEffects()
            return EquipmentEffects(
                state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'aiming': True}))],
            )
        new_stacks = min(MAX_STACKS, state.stacks + 1)
        new_state = state.model_copy(update={
            'stacks': new_stacks,
            'icd_ready': False,
            'aiming': True,
            'leave_src': None,
        })
        explain(SOURCE, 'aim_stack', owner_id=identity, stacks=new_stacks)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[
                StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
                StateEvent(source_id=identity, key=LEAVE_KEY, operation='clear'),
            ],
        )
    if state.aiming:
        return _schedule_leave(identity, state)
    return EquipmentEffects()


def on_transition_leave(context, request, next_active_index):
    identity = context.character.id
    if request.party[next_active_index].character.id == identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.aiming or (state.stacks > 0 and state.leave_src is None):
        return _schedule_leave(identity, state)
    return EquipmentEffects()


def expire_in_place(state, key):
    if key == ICD_KEY:
        state.icd_ready = True
    elif key == LEAVE_KEY:
        state.stacks = 0
        state.leave_src = None
    else:
        raise ValueError(f'Unknown Flower-Wreathed Feathers window: {key}')


def expire_flower_wreathed_feathers(request, source_id, window='leave', *, explanation=None):
    """显式接口：``window`` 为 'leave' 或 'icd'；返回新请求。"""
    key = {'leave': LEAVE_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Flower-Wreathed Feathers', explanation=explanation, window=window,
    )


class FlowerWreathedFeathers(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_cast_action(context, request)

    def on_transition(self, context, request, next_active_index):
        return on_transition_leave(context, request, next_active_index)
