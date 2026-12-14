"""宗室系列武器：非暴击伤害叠层提升暴击率，暴击后清空。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from .definition import INTERVAL, MAX_STACKS

ICD_KEY = 'royal.icd'


def collect_passive_buffs(context):
    source = f'weapon:{context.weapon.key}'
    stacks = context.state.effect(source).stacks
    if not stacks:
        return []
    meta, _, _, (crit_per_stack,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·专注', crit_rate=crit_per_stack * stacks),
        source,
        'stacks',
        owner_id=context.character.id,
    )]


def _apply_damage_outcome(context, critical):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    state = context.state.effect(source)
    if critical:
        if state.stacks == 0:
            observe(source, 'stacks', owner_id=identity, reason='critical_no_stacks')
            return EquipmentEffects()
        new = state.model_copy(update={'stacks': 0})
        explain(source, 'stacks', owner_id=identity, stacks=0, cleared=True)
        return EquipmentEffects(state_changes=[StateChange(identity, source, new)])
    if not state.ready:
        observe(source, 'stacks', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'stacks': min(MAX_STACKS, state.stacks + 1), 'ready': False})
    explain(source, 'stacks', owner_id=identity, stacks=new.stacks)
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new)],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)],
    )


def handle_hit(context, request, skill, result, hit_context):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    if not hit_context.hit:
        observe(source, 'stacks', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    damage = result.critical if hit_context.critical else result.non_critical
    if damage <= 0:
        observe(source, 'stacks', owner_id=identity, reason='zero_damage')
        return EquipmentEffects()
    return _apply_damage_outcome(context, hit_context.critical)


def handle_reaction_damage(context, request, event):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    if event.source_id != identity:
        return EquipmentEffects()
    amount = event.result.amount if event.result.amount is not None else event.result.expected
    if amount <= 0:
        observe(source, 'stacks', owner_id=identity, reason='zero_damage')
        return EquipmentEffects()
    return _apply_damage_outcome(context, event.result.critical_hit)


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Royal window: {key}')
    state.ready = True


class Royal(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return handle_hit(context, request, skill, result, hit_context)

    def on_reaction_damage(self, context, request, event):
        return handle_reaction_damage(context, request, event)
