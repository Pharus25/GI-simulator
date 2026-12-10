"""帷间夜曲：常驻生命值、丰饶海的神酒与回能；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, KEY, WINE_NAME, WINE_DURATION, ENERGY_INTERVAL

WINE_KEY = 'nocturnes.wine'
ICD_KEY = 'nocturnes.icd'
LUNAR = frozenset({Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE})


def collect_passive_buffs(context):
    meta, _, _, (hp, _, wine_hp, _) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = [collected(Buff(name=meta['name'], hp_percent=hp), SOURCE, 'hp', owner_id=owner)]
    if context.state.effect(SOURCE).wine_active:
        buffs.append(collected(Buff(name=f'{meta["name"]}·{WINE_NAME}', hp_percent=wine_hp), SOURCE, 'wine',
                               owner_id=owner))
    return buffs


def gain_wine(context):
    identity = context.character.id
    _, _, _, (_, energy, _, _) = resolve_weapon_properties(context.weapon)
    state = context.state.effect(SOURCE)
    new = state.model_copy(update={'wine_active': True, 'ready': False})
    events = [StateEvent(source_id=identity, key=WINE_KEY, operation='refresh', duration=WINE_DURATION)]
    energy_events = []
    if state.ready:
        events.append(StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ENERGY_INTERVAL))
        energy_events.append(EnergyEvent(kind='direct_energy', source_id=identity, target_id=identity, amount=energy,
                                         reason=WINE_NAME))
    explain(SOURCE, 'wine', owner_id=identity, duration=WINE_DURATION, energy=bool(energy_events))
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new)], state_events=events,
                            energy_events=energy_events)


def on_reaction(context, request, event):
    if not isinstance(event, ReactionEvent) or event.reaction not in LUNAR or event.source_id != context.character.id:
        return EquipmentEffects()
    return gain_wine(context)


def on_lunar_damage(context, request, event):
    result = event.result
    identity = context.character.id
    if result.breakdown.reaction not in LUNAR or identity not in {c.source_id for c in result.contributions}:
        return EquipmentEffects()
    return gain_wine(context)


def lunar_modifiers(context, request, damage):
    identity = context.character.id
    if (damage.reaction not in LUNAR or not context.state.effect(SOURCE).wine_active
            or identity not in {c.source_id for c in damage.contributors}):
        return {}
    meta, _, _, (_, _, _, crit_damage) = resolve_weapon_properties(context.weapon)
    return {identity: [ReactionModifier(name=f'{meta["name"]}·{WINE_NAME}', reactions=set(LUNAR),
                                        crit_damage=crit_damage)]}


def expire_in_place(state, key):
    if key == WINE_KEY:
        state.wine_active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f"Unknown Nocturne's Curtain Call window: {key}")


def expire_nocturnes(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'wine' 或 'icd'；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError("Nocturne's Curtain Call expiry requires its equipped holder")
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'wine': WINE_KEY, 'icd': ICD_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class NocturnesCurtainCall(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)

    def on_reaction_damage(self, context, request, event):
        return on_lunar_damage(context, request, event)

    def prepare_reaction_damage(self, context, request, damage):
        return lunar_modifiers(context, request, damage)
