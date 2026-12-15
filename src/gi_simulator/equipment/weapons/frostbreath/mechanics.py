"""寒息：装备者触发冰/水相关反应后提升攻击力并为其他队友恢复能量（16 秒限频，后台也可触发）。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ATK_KEY, BUFF_DURATION, ICD_KEY, ICD_SECONDS, KEY, PASSIVE_NAME, SOURCE

_DIRECT_HYDRO_CRYO_REACTIONS = frozenset({
    Reaction.MELT,
    Reaction.FREEZE,
    Reaction.SHATTER,
    Reaction.SUPERCONDUCT,
    Reaction.VAPORIZE,
    Reaction.ELECTRO_CHARGED,
    Reaction.BLOOM,
    Reaction.LUNAR_CHARGED,
    Reaction.LUNAR_BLOOM,
    Reaction.LUNAR_CRYSTALLIZE,
    Reaction.STELLAR_CONDUCT,
    Reaction.STELLAR_SWIRL,
})
_ELEMENTAL_HYDRO_CRYO_REACTIONS = frozenset({Reaction.SWIRL, Reaction.CRYSTALLIZE})
_HYDRO_CRYO_ELEMENTS = frozenset({Element.CRYO, Element.HYDRO})


def is_hydro_or_cryo_reaction(event):
    if event.reaction in _DIRECT_HYDRO_CRYO_REACTIONS:
        return True
    if event.reaction in _ELEMENTAL_HYDRO_CRYO_REACTIONS:
        return any(el in _HYDRO_CRYO_ELEMENTS for el in event.elements)
    return False


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.atk_active:
        return []
    meta, _, _, (atk_percent, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
        SOURCE, 'reaction_buff', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    if not is_hydro_or_cryo_reaction(event):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'reaction_buff', owner_id=identity, reason='icd_not_ready', reaction=event.reaction.value)
        return EquipmentEffects()
    meta, _, _, (_, energy_restore) = resolve_weapon_properties(context.weapon)
    new_state = state.model_copy(update={'atk_active': True, 'ready': False})
    reason = f'{meta["name"]}·{PASSIVE_NAME}'
    energy_events = [
        EnergyEvent(
            kind='direct_energy',
            source_id=identity,
            target_id=member.character.id,
            amount=energy_restore,
            reason=reason,
        )
        for member in request.party
        if member.character.id != identity
    ]
    explain(
        SOURCE, 'reaction_buff', owner_id=identity,
        reaction=event.reaction.value, duration=BUFF_DURATION, energy=energy_restore,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ATK_KEY, operation='refresh', duration=BUFF_DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
        ],
        energy_events=energy_events,
    )


def expire_in_place(state, key):
    if key == ATK_KEY:
        state.atk_active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Frostbreath window: {key}')


def expire_frostbreath(request, source_id, window='atk', *, explanation=None):
    """显式接口：15 秒攻击力加成或 16 秒限频结束；返回新请求。"""
    key = {'atk': ATK_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Frostbreath', explanation=explanation, window=window,
    )


class Frostbreath(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
