"""鹮穿之喙：前台重击命中叠层提升元素精通（至多 2 层，6 秒刷新，0.5 秒间隔）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_SECONDS,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    STACKS_KEY,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.stacks:
        return []
    meta, _, _, (em_per_stack,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
            elemental_mastery=em_per_stack * state.stacks,
        ),
        SOURCE, 'stacks', owner_id=context.character.id,
    )]


def on_charged_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'stacks', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'stacks', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type != 'charged':
        observe(SOURCE, 'stacks', owner_id=identity, reason='not_charged_attack')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.icd_ready:
        observe(SOURCE, 'stacks', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()

    stacks = min(MAX_STACKS, state.stacks + 1)
    new_state = state.model_copy(update={'stacks': stacks, 'icd_ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=stacks, duration=BUFF_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
            StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=BUFF_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.icd_ready = True
    else:
        raise ValueError(f'Unknown Ibis Piercer window: {key}')


def expire_ibis_piercer(request, source_id, window='stacks', *, explanation=None):
    """显式接口：``window`` 为 'stacks' 或 'icd'；返回新请求。"""
    key = {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Ibis Piercer', explanation=explanation, window=window,
    )


class IbisPiercer(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_charged_hit(context, request, skill, result, hit_context)
