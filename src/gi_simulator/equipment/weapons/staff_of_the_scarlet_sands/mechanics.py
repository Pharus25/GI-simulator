"""赤沙之杖：元素精通转攻击力、战技命中叠层与持续时间刷新。"""
from gi_simulator.models import Buff
from gi_simulator.models.buffs import StatConversion
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_NAME,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    MAX_STACKS,
    SOURCE,
    STACK_DURATION,
    STACKS_KEY,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    meta, _, _, (base_ratio, per_stack_ratio) = resolve_weapon_properties(context.weapon)
    total_ratio = base_ratio + per_stack_ratio * state.stacks
    name = meta['name'] if state.stacks == 0 else f'{meta["name"]}·{BUFF_NAME}×{state.stacks}'
    return [collected(
        Buff(
            name=name,
            conversions=[StatConversion(source='elemental_mastery', target='flat_attack', ratio=total_ratio / 100)],
        ),
        SOURCE,
        'em_to_atk',
        owner_id=context.character.id,
    )]


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit or skill.damage_type != 'skill':
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'stacks', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.icd_count >= MAX_STACKS:
        return EquipmentEffects()
    new = state.model_copy(update={
        'stacks': min(MAX_STACKS, state.stacks + 1),
        'icd_count': state.icd_count + 1,
    })
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks, duration=STACK_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[
            StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=STACK_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='activate', duration=ICD_SECONDS),
        ],
    )


def expire_in_place(state, window_key):
    if window_key == STACKS_KEY:
        state.stacks = 0
    elif window_key == ICD_KEY:
        state.icd_count = max(0, state.icd_count - 1)
    else:
        raise ValueError(f'Unknown Staff of the Scarlet Sands window: {window_key}')


def expire_staff_of_the_scarlet_sands(request, source_id, window='stacks', *, explanation=None):
    """显式接口：``window`` 为 'stacks'（层数结束）或 'icd'（释放 1 次 0.3 秒叠层计数）；返回新请求。"""
    window_key = {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Staff of the Scarlet Sands',
        explanation=explanation,
        window=window,
    )


class StaffOfTheScarletSands(EquipmentEffect):
    """只实现需要的阶段：collect_buffs 返回精通转攻击力，on_hit 处理战技命中叠层。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
