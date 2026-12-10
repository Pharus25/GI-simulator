"""鹤鸣余音：全队下落攻击增伤与下落命中回能。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import EnergyEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_DURATION,
    BUFF_KEY,
    BUFF_NAME,
    ENERGY_ICD,
    ENERGY_ICD_KEY,
    KEY,
    SOURCE,
)


def party_plunge_buffs(context, request, index):
    if not context.state.effect(SOURCE).buff_active:
        return []
    meta, _, _, (plunge_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{BUFF_NAME}',
            damage_bonus=plunge_bonus,
            damage_types=['plunge'],
        ),
        SOURCE,
        'plunge_buff',
        owner_id=context.character.id,
    )]


def observe_plunge_damage(context, request, event):
    if event.skill.damage_type != 'plunge':
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    updates = {}
    state_events = []
    energy_events = []

    if event.source_id == identity:
        if not state.buff_active:
            updates['buff_active'] = True
        state_events.append(StateEvent(
            source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION
        ))

    if state.energy_ready:
        _, _, _, (_, energy_restore) = resolve_weapon_properties(context.weapon)
        updates['energy_ready'] = False
        state_events.append(StateEvent(
            source_id=identity, key=ENERGY_ICD_KEY, operation='refresh', duration=ENERGY_ICD
        ))
        energy_events.append(EnergyEvent(
            kind='direct_energy', source_id=identity, target_id=identity, amount=energy_restore, reason=BUFF_NAME
        ))

    if not state_events and not energy_events:
        return EquipmentEffects()

    new_state = state.model_copy(update=updates) if updates else state
    state_changes = [StateChange(identity, SOURCE, new_state)] if updates else []
    explain(
        SOURCE, 'on_damage', owner_id=identity, attacker=event.source_id,
        buff_refreshed=(event.source_id == identity), energy_restored=bool(energy_events),
    )
    return EquipmentEffects(
        state_changes=state_changes,
        state_events=state_events,
        energy_events=energy_events,
    )


def expire_in_place(state, window_key):
    if window_key == BUFF_KEY:
        state.buff_active = False
    elif window_key == ENERGY_ICD_KEY:
        state.energy_ready = True
    else:
        raise ValueError(f"Unknown Crane's Echoing Call window: {window_key}")


def expire_cranes_echoing_call(request, source_id, window='plunge_buff', *, explanation=None):
    """显式接口：``window`` 为 'plunge_buff' 或 'energy_icd'。"""
    window_key = {'plunge_buff': BUFF_KEY, 'energy_icd': ENERGY_ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label="Crane's Echoing Call",
        explanation=explanation,
        window=window,
    )


class CranesEchoingCall(EquipmentEffect):
    """鹤鸣余音：装备者下落命中提升全队下落伤害，全队下落命中为装备者回能。"""

    def party_buffs(self, context, request, index):
        return party_plunge_buffs(context, request, index)

    def on_party_damage(self, context, request, event):
        return observe_plunge_damage(context, request, event)
