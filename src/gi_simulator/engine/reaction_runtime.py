"""Shared party-stat and hook adapters for direct and scheduled reactions."""
from copy import deepcopy
from dataclasses import dataclass
from gi_simulator.models.reactions import ReactionContributor, ReactionDamageRequest, ReactionDamageResolvedEvent
from gi_simulator.models.actions import ActionEffects
from .member_stats import resolve_member_snapshot
from .reactions import calculate_reaction_damage
from .effects import active_buffs, apply_effects_in_place, apply_equipment_changes
from .action_log import explained


def contributor_from_snapshot(character, snapshot, enemy, *, element, base_damage=0, scaling_stat=None):
    totals, stats = snapshot.totals, snapshot.stats
    return ReactionContributor(source_id=character.id, level=character.level,
        mastery=stats['elemental_mastery'], base_damage=base_damage,
        crit_rate=stats['crit_rate'], crit_damage=max(0, stats['crit_damage'] + totals.get('elemental_crit_damage', {}).get(element, 0)),
        resistance=enemy.resistance_for(element) - totals.get('resistance_shred', 0)
            - totals.get('elemental_resistance_shred', {}).get(element, 0),
        modifiers=totals.get('reaction_modifiers', []), scaling_stat=scaling_stat,
        buff_usages=[u.model_copy(deep=True) for u in snapshot.buff_usages])


@explained('reaction_inputs')
def build_reaction_request(world, reaction, element, owners, *, origin='indirect', coefficient=None,
                           skill=None, extra_buffs=(), amplifying=1):
    from gi_simulator.models.base import parse_element
    element = parse_element(element)
    contributors = []
    for index, member in enumerate(world.party):
        if member.character.id not in owners:
            continue
        snapshot = resolve_member_snapshot(world, index, element=element,
            damage_type=skill.damage_type if skill else None,
            extra_buffs=[*active_buffs(world.enemy_buffs), *extra_buffs])
        base = snapshot.stats[skill.scaling_stat.value] * skill.multiplier if skill else 0
        contributors.append(contributor_from_snapshot(member.character, snapshot, world.enemy, element=element,
            base_damage=base, scaling_stat=skill.scaling_stat.value if skill else None))
    return ReactionDamageRequest(reaction=reaction, element=element, origin=origin,
        contributors=contributors, coefficient=coefficient, amplifying_multiplier=amplifying)


def merge_reaction_effects(target, incoming):
    for field in ('applied_effects', 'state_events', 'energy_events', 'followups', 'periodic_effects', 'report_log'):
        getattr(target, field).extend(getattr(incoming, field))
    for owner, report in incoming.character_reports.items():
        if owner not in target.character_reports:
            target.character_reports[owner] = report
        else:
            existing = target.character_reports[owner]
            for name in type(report).model_fields:
                value = getattr(report, name)
                if isinstance(value, list):
                    getattr(existing, name).extend(value)


@dataclass
class PreparedReactionDamage:
    result: object
    changes: list
    effects: ActionEffects
    committed: bool = False

    def commit(self, world, effects):
        if self.committed:
            raise ValueError('Reaction damage preparation was already committed')
        for owner, name, value in self.changes:
            setattr(world.character_states[owner], name, value)
        apply_effects_in_place(world, self.effects.applied_effects)
        merge_reaction_effects(effects, self.effects)
        self.committed = True


def prepare_reaction_damage(world, damage):
    """Preview consumable character modifiers on a copy; commit only on success."""
    from gi_simulator.skills.runtime import party_handlers
    from gi_simulator.extensions.registry import character_registration
    from gi_simulator.models.trace import BuffOrigin
    from gi_simulator.equipment.runtime import equipped_registrations, _member_context
    copied = world.model_copy(deep=True)
    damage = damage.model_copy(deep=True)
    effects = ActionEffects()
    for handler, owner in party_handlers(copied, 'prepare_reaction_damage', with_owner=True):
        if handler.prepare_reaction_damage is None:
            continue
        counts = {c.source_id: len(c.modifiers) for c in damage.contributors}
        handler.prepare_reaction_damage(copied, damage, effects)
        key = character_registration(owner).key
        for contribution in damage.contributors:
            for modifier in contribution.modifiers[counts.get(contribution.source_id, 0):]:
                if modifier.origin is None:
                    modifier.origin = BuffOrigin(source=f'character:{key}', owner_id=owner,
                                                mechanism_id=f'character:{key}.prepare_reaction_damage')
    for index, member in enumerate(copied.party):
        for registration in equipped_registrations(member):
            modifiers = registration.effect().prepare_reaction_damage(_member_context(copied, index),
                                                                       copied, damage.model_copy(deep=True))
            for contribution in damage.contributors:
                for modifier in modifiers.get(contribution.source_id, ()):
                    modifier = modifier.model_copy(deep=True)
                    if not modifier.name:
                        modifier.name = f'{registration.qualified_key} 反应修正'
                    if modifier.origin is None:
                        modifier.origin = BuffOrigin(source=registration.qualified_key, owner_id=member.character.id,
                            mechanism_id=f'{registration.qualified_key}.prepare_reaction_damage')
                    contribution.modifiers.append(modifier)
    result = calculate_reaction_damage(damage)
    changes = [(owner, name, deepcopy(getattr(state, name)))
               for owner, state in copied.character_states.items()
               for name in type(state).model_fields
               if getattr(state, name) != getattr(world.character_states[owner], name)]
    return PreparedReactionDamage(result, changes, effects)


def observe_reaction_damage(world, owner, result, effects):
    from gi_simulator.skills.runtime import observe_party
    from gi_simulator.equipment.runtime import party_dispatch
    event = ReactionDamageResolvedEvent(source_id=owner, result=result)
    first = len(effects.applied_effects)
    observe_party(world, 'on_reaction_damage', event, effects)
    apply_equipment_changes(world, party_dispatch(world, 'on_reaction_damage', event), effects)
    apply_effects_in_place(world, effects.applied_effects[first:])
