"""笛剑：前台普通攻击或重击命中积攒和音，满 5 个清空并触发物理伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, observe
from ..builds import resolve_weapon_properties
from .definition import SOURCE, DURATION, INTERVAL, MAX_STACKS

STACK_KEY = 'theflute.stacks'
ICD_KEY = 'theflute.icd'
PROC_KEY = 'theflute.proc'


def harmonic_damage(weapon):
    """和弦触发的一次物理伤害：攻击力倍率，不属于普攻或重击。"""
    meta, _, _, (ratio,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·和弦', multiplier=ratio, element=Element.NONE)


def gain_harmonic(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'harmonic', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'harmonic', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type not in ('normal', 'charged'):
        observe(SOURCE, 'harmonic', owner_id=identity, reason='damage_type_mismatch')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'harmonic', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    stacks = state.stacks + 1
    if stacks >= MAX_STACKS:
        new = state.model_copy(update={'stacks': 0, 'ready': False})
        explain(SOURCE, 'harmonic', owner_id=identity, stacks=0, triggered=True)
        events = [
            StateEvent(source_id=identity, key=STACK_KEY, operation='clear'),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL),
            StateEvent(source_id=identity, key=PROC_KEY, operation='activate'),
        ]
    else:
        new = state.model_copy(update={'stacks': stacks, 'ready': False})
        explain(SOURCE, 'harmonic', owner_id=identity, stacks=stacks, triggered=False)
        events = [
            StateEvent(source_id=identity, key=STACK_KEY, operation='refresh', duration=DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL),
        ]
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=events)


def expire_in_place(state, key):
    if key == STACK_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown The Flute window: {key}')


class TheFlute(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return gain_harmonic(context, request, skill, result, hit_context)
