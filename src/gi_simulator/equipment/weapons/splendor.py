"""Splendor's two independently gated health triggers."""

from gi_simulator.models import Buff
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.combat_state import StateEvent
from gi_simulator.equipment.weapons.builds import _properties
from ..types import EquipmentEffect


class Splendor(EquipmentEffect):
    def collect_buffs(self, context):
        ranks = _properties(context.weapon)[3]
        state = context.state.splendor
        return [
            Buff(name="静水·生命值", hp_percent=ranks[1] * state.hp_stacks),
            Buff(name="静水·战技", damage_bonus=ranks[0] * state.skill_stacks, damage_types=["skill"]),
        ]

    def on_health_events(self, request, index, events, effects):
        identity = request.party[index].character.id
        state = request.equipment_states.setdefault(identity, EquipmentState()).splendor
        triggers = request.splendor_triggers.get(identity)
        for own, field, limit in ((True, "skill_stacks", 3), (False, "hp_stacks", 2)):
            if not any((e.target_id == identity) == own and e.before != e.after for e in events):
                continue
            ready = getattr(triggers, "self_ready" if own else "teammate_ready", None)
            if ready is None:
                raise ValueError("Explicit Splendor health trigger confirmation required")
            if ready:
                setattr(state, field, min(limit, getattr(state, field) + 1))
                effects.state_events.append(
                    StateEvent(
                        source_id=identity, key="splendor." + field, operation="refresh", duration=6, amount=1
                    )
                )
                # One confirmed gate can be consumed only once in this action.
                setattr(triggers, "self_ready" if own else "teammate_ready", False)


def expire_splendor(request, source_id, window):
    updated = request.model_copy(deep=True)
    member = next((m for m in updated.party if m.character.id == source_id), None)
    if member is None or member.weapon is None or member.weapon.key != "splendoroftranquilwaters":
        raise ValueError("Splendor expiry requires its equipped holder")
    state = updated.equipment_states.setdefault(source_id, EquipmentState()).splendor
    if window == "skill":
        state.skill_stacks = 0
    elif window == "hp":
        state.hp_stacks = 0
    else:
        raise ValueError("Unknown Splendor window")
    from gi_simulator.engine.health import sync_health

    sync_health(updated)
    return updated
