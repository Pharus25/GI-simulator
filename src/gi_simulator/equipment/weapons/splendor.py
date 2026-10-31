"""Splendor's two independently gated health triggers."""

from gi_simulator.models import Buff
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.events import StateEvent
from gi_simulator.equipment.weapons.builds import _properties
from ..types import EquipmentEffect, EquipmentEffects, StateChange, InputChange
from gi_simulator.extensions.registry import equipment_input


class Splendor(EquipmentEffect):
    def collect_buffs(self, context):
        ranks = _properties(context.weapon)[3]
        state = context.state.effect('weapon:splendoroftranquilwaters')
        return [
            Buff(name="静水·生命值", hp_percent=ranks[1] * state.hp_stacks),
            Buff(name="静水·战技", damage_bonus=ranks[0] * state.skill_stacks, damage_types=["skill"]),
        ]

    def on_health_events(self, context, request, events):
        identity = context.character.id
        key = 'weapon:splendoroftranquilwaters'
        state = context.state.effect(key).model_copy(deep=True)
        triggers = equipment_input(request, identity, key).model_copy(deep=True)
        effects = EquipmentEffects()
        changed = False
        for own, field, limit in ((True, 'skill_stacks', 3), (False, 'hp_stacks', 2)):
            if not any((e.target_id == identity) == own and e.before != e.after for e in events):
                continue
            gate = 'self_ready' if own else 'teammate_ready'
            ready = getattr(triggers, gate)
            if ready is None:
                raise ValueError('Explicit Splendor health trigger confirmation required')
            if ready:
                changed = True
                setattr(state, field, min(limit, getattr(state, field) + 1))
                setattr(triggers, gate, False)
                effects.state_events.append(StateEvent(source_id=identity, key='splendor.' + field,
                                                       operation='refresh', duration=6, amount=1))
        effects.state_changes.append(StateChange(identity, key, state))
        if changed:
            effects.input_changes.append(InputChange(identity, key, triggers))
        return effects


def expire_splendor(request, source_id, window):
    from gi_simulator.catalog.references import resolve_character_id
    from gi_simulator.models.registered import normalize_extensions
    source_id = resolve_character_id(source_id)
    updated = request.model_copy(deep=True)
    normalize_extensions(updated)
    member = next((m for m in updated.party if m.character.id == source_id), None)
    if member is None or member.weapon is None or member.weapon.key != "splendoroftranquilwaters":
        raise ValueError("Splendor expiry requires its equipped holder")
    state = updated.equipment_states.setdefault(source_id, EquipmentState()).effect('weapon:splendoroftranquilwaters')
    if window == "skill":
        state.skill_stacks = 0
    elif window == "hp":
        state.hp_stacks = 0
    else:
        raise ValueError("Unknown Splendor window")
    from gi_simulator.engine.health import sync_health

    sync_health(updated)
    return updated


from .validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 2)
    check_description(entry, f'装备者的当前生命值提升或降低时，元素战技造成的伤害提升{values[0]}，该效果持续6秒，至多叠加3次，每0.2秒至多触发一次；队伍中其他角色的当前生命值提升或降低时，装备者的生命值上限提升{values[1]}，该效果持续6秒，至多叠加2次，每0.2秒至多触发一次。装备者处于队伍后台时，依然能触发上述效果。')
    return parsed


def passive_summary(ranks):
    return dict(skill_bonus_per_stack=ranks[0], hp_percent_per_stack=ranks[1])
