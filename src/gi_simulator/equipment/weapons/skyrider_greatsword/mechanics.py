"""飞天大御剑：在场普攻/重击命中叠层提升攻击力，0.5 秒限频，6 秒刷新持续。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    DURATION,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    STACKS_KEY,
)


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=bonus * stacks),
        SOURCE,
        'stacks',
        owner_id=context.character.id,
    )]


def gain_stack(context, request, skill, result, hit_context):
    if skill.damage_type not in ('normal', 'charged'):
        return EquipmentEffects()
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'stacks', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'stacks', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'stacks', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[
            StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Skyrider Greatsword window: {key}')


def expire_skyrider_greatsword(request, source_id, window='stacks', *, explanation=None):
    """显式接口：``window`` 为 'stacks' 或 'icd'；返回新请求。"""
    key = {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Skyrider Greatsword', explanation=explanation, window=window,
    )


class SkyriderGreatsword(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
