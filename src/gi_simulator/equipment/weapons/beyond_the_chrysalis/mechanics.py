"""蝶变：施放战技或爆发时依次获得三种效果，退场重置；返回描述，不修改调用方状态。"""
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import EnergyEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.engine.action_log import trace_scope
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import (SOURCE, KEY, SEQUENCE, DEVOTION_NAME, DEFIANCE_NAME, EFFECT_DURATION, ENERGY_INTERVAL,
                         DEVOTION_KEY, DEFIANCE_KEY, ENERGY_ICD_KEY)
from .models import BeyondTheChrysalisState


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).devotion:
        return []
    meta, _, _, (crit_damage, _, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·{DEVOTION_NAME}', crit_damage=crit_damage), SOURCE, 'devotion',
                      owner_id=context.character.id)]


def stellar_swirl_modifiers(context, request, damage):
    identity = context.character.id
    if damage.reaction != Reaction.STELLAR_SWIRL or not context.state.effect(SOURCE).defiance:
        return {}
    meta, _, _, (_, bonus, _, _) = resolve_weapon_properties(context.weapon)
    return {identity: [ReactionModifier(name=f'{meta["name"]}·{DEFIANCE_NAME}', reactions={Reaction.STELLAR_SWIRL},
                                        damage_bonus=bonus)]}


def advance_sequence(context, request):
    identity = context.character.id
    if cast_kind(request) is None or request.followup is not None or context.off_field:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    _, _, _, (_, _, energy, _) = resolve_weapon_properties(context.weapon)
    current = SEQUENCE[state.next_effect]
    update = {'next_effect': (state.next_effect + 1) % len(SEQUENCE)}
    effects = EquipmentEffects()
    if state.next_effect == 0:
        update['devotion'] = True
        effects.state_events.append(StateEvent(source_id=identity, key=DEVOTION_KEY, operation='refresh',
                                               duration=EFFECT_DURATION))
    elif state.next_effect == 1:
        update['defiance'] = True
        effects.state_events.append(StateEvent(source_id=identity, key=DEFIANCE_KEY, operation='refresh',
                                               duration=EFFECT_DURATION))
    elif state.energy_ready:
        update['energy_ready'] = False
        effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=identity, target_id=identity,
                                                 amount=energy, reason='蝶变·丰获之风'))
        effects.state_events.append(StateEvent(source_id=identity, key=ENERGY_ICD_KEY, operation='refresh',
                                               duration=ENERGY_INTERVAL))
    explain(SOURCE, 'sequence', owner_id=identity, effect=current,
            triggered=state.next_effect != 2 or state.energy_ready)
    effects.state_changes.append(StateChange(identity, SOURCE, state.model_copy(update=update)))
    return effects


def reset_on_leave(context, *, entering):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if entering or state == BeyondTheChrysalisState():
        return EquipmentEffects()
    explain(SOURCE, 'reset', owner_id=identity)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, BeyondTheChrysalisState())],
        state_events=[StateEvent(source_id=identity, key=k, operation='clear')
                      for k in (DEVOTION_KEY, DEFIANCE_KEY, ENERGY_ICD_KEY)])


def expire_in_place(state, key):
    if key == DEVOTION_KEY:
        state.devotion = False
    elif key == DEFIANCE_KEY:
        state.defiance = False
    elif key == ENERGY_ICD_KEY:
        state.energy_ready = True
    else:
        raise ValueError(f'Unknown Beyond the Chrysalis window: {key}')


def expire_chrysalis(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'devotion'、'defiance' 或 'energy'（限频结束）；返回新请求。"""
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    with trace_scope(explanation, phase='expiry'):
        source_id = resolve_character_id(source_id)
        updated = request.model_copy(deep=True)
        normalize_extensions(updated)
        member = next((m for m in updated.party if m.character.id == source_id), None)
        if member is None or member.weapon is None or member.weapon.key != KEY:
            raise ValueError('Beyond the Chrysalis expiry requires its equipped holder')
        state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect(SOURCE)
        expire_in_place(state, {'devotion': DEVOTION_KEY, 'defiance': DEFIANCE_KEY,
                                'energy': ENERGY_ICD_KEY}.get(window, window))
        explain(SOURCE, 'expiry', owner_id=source_id, window=window, state_after=state.model_dump())
        return updated


class BeyondTheChrysalis(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def prepare_reaction_damage(self, context, request, damage):
        return stellar_swirl_modifiers(context, request, damage)

    def on_cast(self, context, request):
        return advance_sequence(context, request)

    def on_switch(self, context, *, entering):
        return reset_on_leave(context, entering=entering)
