"""和璞鸢：在场命中叠层、满层增伤与持续时间刷新。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ICD_KEY,
    KEY,
    MAX_STACKS,
    PASSIVE_NAME,
    SOURCE,
    STACK_DURATION,
    STACK_INTERVAL,
    STACKS_KEY,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if state.stacks <= 0:
        return []
    meta, _, _, (per_stack, max_dmg) = resolve_weapon_properties(context.weapon)
    attack = per_stack * state.stacks
    damage_bonus = max_dmg if state.stacks == MAX_STACKS else 0.0
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
            attack_percent=attack,
            damage_bonus=damage_bonus,
        ),
        SOURCE,
        'stacks',
        owner_id=context.character.id,
    )]


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[
            StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=STACK_INTERVAL),
        ],
    )


def expire_in_place(state, window_key):
    if window_key == STACKS_KEY:
        state.stacks = 0
    elif window_key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Primordial Jade Winged-Spear window: {window_key}')


def expire_primordial_jade_winged_spear(request, source_id, window='stacks', *, explanation=None):
    """显式接口：``window`` 为 'stacks'（层数结束）或 'icd'（叠层间隔结束）；返回新请求。"""
    window_key = {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Primordial Jade Winged-Spear',
        explanation=explanation,
        window=window,
    )


class PrimordialJadeWingedSpear(EquipmentEffect):
    """只实现需要的阶段：collect_buffs 是只读查询，触发与层数放在事件阶段。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
