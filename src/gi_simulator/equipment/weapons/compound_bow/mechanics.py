"""钢轮弓：前台普通攻击或重击命中后叠层提升攻击力与普通攻击速度（0.3 秒限频，至多 4 层）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, ICD_KEY, ICD_SECONDS, KEY, MAX_STACKS, PASSIVE_NAME, SOURCE, STACKS_KEY


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.stacks:
        return []
    meta, _, _, (atk_per_stack, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_per_stack * state.stacks),
        SOURCE, 'stacks', owner_id=context.character.id,
    )]


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'stacks', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'stacks', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type not in ('normal', 'charged'):
        observe(SOURCE, 'stacks', owner_id=identity, reason='damage_type_mismatch')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'stacks', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new_state.stacks, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=STACKS_KEY, operation='refresh', duration=BUFF_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key == STACKS_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Compound Bow window: {key}')


def expire_compound_bow(request, source_id, window='stacks', *, explanation=None):
    """显式接口：6 秒叠层窗口或 0.3 秒限频结束；返回新请求。"""
    key = {'stacks': STACKS_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Compound Bow', explanation=explanation, window=window,
    )


class CompoundBow(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
