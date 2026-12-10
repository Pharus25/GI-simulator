"""铁蜂刺：造成元素伤害后叠层增伤；返回描述，不修改调用方状态。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, DURATION, INTERVAL, MAX_STACKS

STACK_KEY = 'ironsting.stacks'
ICD_KEY = 'ironsting.icd'


def collect_passive_buffs(context):
    stacks = context.state.effect(SOURCE).stacks
    if not stacks:
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], damage_bonus=bonus * stacks), SOURCE, 'stacks',
                      owner_id=context.character.id)]


def gain_stack(context, request, skill, result, hit_context):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not hit_context.hit or skill.element == Element.NONE or not state.ready:
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(SOURCE, 'stacks', owner_id=identity, stacks=new.stacks)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=[
        StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=DURATION),
        StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)])


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Iron Sting window: {key}')


class IronSting(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
