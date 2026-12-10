"""尘光七谕：常驻攻击力、造盾触发先导之光（场上全额 / 后台魔导 50%）与 14 秒冷却回能。"""
from gi_simulator.catalog.affiliations import is_hexerei, secret_rite
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import Buff
from gi_simulator.models.events import EnergyEvent, ShieldEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ENERGY_ICD,
    ENERGY_ICD_KEY,
    KEY,
    LIGHT_DURATION,
    LIGHT_KEY,
    LIGHT_NAME,
    OFF_FIELD_HEXEREI_RATIO,
    SATIETY_NAME,
    SOURCE,
)


def compute_light_bonus(request, holder_index, weapon):
    _, _, _, (_, per_1000, max_bonus, _) = resolve_weapon_properties(weapon)
    holder_atk = resolve_member_stats(request, holder_index, non_extra=True)['attack']
    return min(holder_atk / 1000.0 * per_1000, max_bonus)


def collect_passive_buffs(context):
    meta, _, _, (atk_pct, _, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=meta['name'], attack_percent=atk_pct),
        SOURCE,
        'atk',
        owner_id=context.character.id,
    )]


def party_light_buffs(context, request, index):
    state = context.state.effect(SOURCE)
    if not state.light_active or state.cached_bonus <= 0:
        return []
    if index == request.active_index:
        factor = 1.0
    elif secret_rite(request.party) and is_hexerei(request.party[index].character):
        factor = OFF_FIELD_HEXEREI_RATIO
    else:
        return []
    meta, _, _, _ = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{LIGHT_NAME}', damage_bonus=state.cached_bonus * factor),
        SOURCE,
        'light',
        owner_id=context.character.id,
    )]


def on_shield_created(context, request, event):
    identity = context.character.id
    if not isinstance(event, ShieldEvent) or event.source_id != identity:
        return EquipmentEffects()
    holder_index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    bonus = compute_light_bonus(request, holder_index, context.weapon)

    state = context.state.effect(SOURCE)
    updates = {'light_active': True, 'cached_bonus': bonus}
    state_events = [StateEvent(
        source_id=identity, key=LIGHT_KEY, operation='refresh', duration=LIGHT_DURATION
    )]
    energy_events = []

    if state.energy_ready:
        _, _, _, (_, _, _, energy_restore) = resolve_weapon_properties(context.weapon)
        updates['energy_ready'] = False
        state_events.append(StateEvent(
            source_id=identity, key=ENERGY_ICD_KEY, operation='refresh', duration=ENERGY_ICD
        ))
        energy_events.append(EnergyEvent(
            kind='direct_energy', source_id=identity, target_id=identity, amount=energy_restore, reason=SATIETY_NAME
        ))

    new_state = state.model_copy(update=updates)
    explain(
        SOURCE, 'shield', owner_id=identity, cached_bonus=bonus,
        energy_restored=bool(energy_events),
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=state_events,
        energy_events=energy_events,
    )


def expire_in_place(state, window_key):
    if window_key == LIGHT_KEY:
        state.light_active = False
        state.cached_bonus = 0.0
    elif window_key == ENERGY_ICD_KEY:
        state.energy_ready = True
    else:
        raise ValueError(f'Unknown Angelos Heptades window: {window_key}')


def expire_angelos_heptades(request, source_id, window='light', *, explanation=None):
    """显式接口：``window`` 为 'light' 或 'energy_icd'。"""
    window_key = {'light': LIGHT_KEY, 'energy_icd': ENERGY_ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY,
        lambda s: expire_in_place(s, window_key),
        label='Angelos Heptades',
        explanation=explanation,
        window=window,
    )


class AngelosHeptades(EquipmentEffect):
    """尘光七谕：常驻攻击力、造盾先导之光与回能。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_buffs(self, context, request, index):
        return party_light_buffs(context, request, index)

    def on_event(self, context, request, event):
        return on_shield_created(context, request, event)
