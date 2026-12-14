"""试作斩岩与白影剑：前台普通攻击或重击命中后叠层提升攻击力与防御力。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from .definition import DURATION, INTERVALS, MAX_STACKS, PASSIVE_NAMES


def collect_passive_buffs(context):
    key = context.weapon.key
    source = f'weapon:{key}'
    stacks = context.state.effect(source).stacks
    if not stacks:
        return []
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    total = bonus * stacks
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAMES[key]}', attack_percent=total, defense_percent=total),
        source,
        'stacks',
        owner_id=context.character.id,
    )]


def gain_stack(context, request, skill, result, hit_context):
    key = context.weapon.key
    source = f'weapon:{key}'
    identity = context.character.id
    if context.off_field:
        observe(source, 'stacks', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(source, 'stacks', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type not in ('normal', 'charged'):
        observe(source, 'stacks', owner_id=identity, reason='damage_type_mismatch')
        return EquipmentEffects()
    state = context.state.effect(source)
    if not state.ready:
        observe(source, 'stacks', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(source, 'stacks', owner_id=identity, stacks=new.stacks)
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new)],
        state_events=[
            StateEvent(source_id=identity, key=f'{key}.stacks', operation='refresh', duration=DURATION),
            StateEvent(source_id=identity, key=f'{key}.icd', operation='refresh', duration=INTERVALS[key]),
        ],
    )


def expire_in_place(state, key):
    if key.endswith('.stacks'):
        state.stacks = 0
    elif key.endswith('.icd'):
        state.ready = True
    else:
        raise ValueError(f'Unknown Prototype Rancour / Whiteblind window: {key}')


class PrototypeRancour(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return gain_stack(context, request, skill, result, hit_context)
