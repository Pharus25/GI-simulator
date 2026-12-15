"""船坞长剑与同效果武器：受治疗或治疗他人获得坚忍标记；在场施放战技或爆发消耗标记提升精通并延迟回能。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import EnergyEvent, HealingResolvedEvent, StateEvent
from ...common import cast_kind
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from .definition import (
    BUFF_DURATION,
    ENERGY_DELAY,
    ICD_DURATION,
    MAX_SYMBOLS,
    SOURCE,
    SYMBOL_DURATION,
    WEAPON_SPECS,
)

SYMBOL_KEY = 'thedockhandsassistant.symbol'
ICD_KEY = 'thedockhandsassistant.icd'
REFUND_KEY = 'thedockhandsassistant.refund'


def refund_effects(request, source_id, consumed):
    """按消耗的坚忍标记数量构造一次直接回能效果；显式接口与按帧适配器共用。"""
    if consumed <= 0:
        return ActionEffects()
    member = next(m for m in request.party if m.character.id == source_id)
    passive_name = WEAPON_SPECS[member.weapon.key]['passive_name']
    meta, _, _, (_, energy_per_symbol) = resolve_weapon_properties(member.weapon)
    return ActionEffects(
        energy_events=[
            EnergyEvent(
                kind='direct_energy',
                source_id=source_id,
                target_id=source_id,
                amount=energy_per_symbol * consumed,
                reason=f'{meta["name"]}·{passive_name}',
            )
        ]
    )


def gain_symbols(context, request, event):
    if not isinstance(event, HealingResolvedEvent):
        return EquipmentEffects()
    identity = context.character.id
    source = f'weapon:{context.weapon.key}'
    if event.health_events is not None:
        gains = sum(
            1
            for e in event.health_events
            if e.reason == 'healing' and (e.source_id == identity or e.target_id == identity) and (e.effective + e.overflow) > 0
        )
    else:
        gains = sum(
            1
            for h in event.healings
            if (event.source_id == identity or h.target_id == identity) and h.amount > 0
        )
    if gains <= 0:
        return EquipmentEffects()
    state = context.state.effect(source)
    new_stacks = min(MAX_SYMBOLS, state.stacks + gains)
    new_state = state.model_copy(update={'stacks': new_stacks})
    explain(source, 'symbols', owner_id=identity, stacks=new_stacks, gains=gains, duration=SYMBOL_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new_state)],
        state_events=[StateEvent(source_id=identity, key=SYMBOL_KEY, operation='refresh', duration=SYMBOL_DURATION)],
    )


def cast_handler(context, request):
    identity = context.character.id
    key = context.weapon.key
    source = f'weapon:{key}'
    passive_name = WEAPON_SPECS[key]['passive_name']
    kind = cast_kind(request)
    if kind not in ('skill', 'burst') or request.followup is not None:
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if request.active_index != index:
        observe(source, 'roused', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(source)
    if state.stacks <= 0:
        observe(source, 'roused', owner_id=identity, reason='no_symbols')
        return EquipmentEffects()
    if not state.ready:
        observe(source, 'roused', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    consumed = state.stacks
    meta, _, _, (em_per_symbol, energy_per_symbol) = resolve_weapon_properties(context.weapon)
    em_bonus = em_per_symbol * consumed
    new_state = state.model_copy(update={'stacks': 0, 'ready': False, 'last_consumed': consumed})
    explain(source, 'roused', owner_id=identity, consumed=consumed, elemental_mastery=em_bonus,
            energy=energy_per_symbol * consumed, delay=ENERGY_DELAY)
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=SYMBOL_KEY, operation='clear'),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_DURATION),
            StateEvent(source_id=identity, key=REFUND_KEY, operation='activate', duration=ENERGY_DELAY),
        ],
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(source, 'roused', identity),
                effect_id=f'{key}.em',
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{passive_name}', elemental_mastery=em_bonus),
                    source,
                    'roused',
                    owner_id=identity,
                ),
            )
        ],
    )


def expire_in_place(state, key):
    if key == SYMBOL_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f"Unknown The Dockhand's Assistant window: {key}")


class TheDockhandsAssistant(EquipmentEffect):
    def on_party_healing(self, context, request, event):
        return gain_symbols(context, request, event)

    def on_cast(self, context, request):
        return cast_handler(context, request)
