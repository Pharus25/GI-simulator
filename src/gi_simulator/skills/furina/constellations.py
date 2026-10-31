from gi_simulator.catalog.characters import FURINA
from gi_simulator.extensions.registry import character_input
"""Furina constellations grouped by trigger; caller owns timing gates."""

from gi_simulator.models.events import StateEvent
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.events import EnergyEvent


def gate(value, name):
    if value is None:
        raise ValueError(f"Explicit {name} confirmation required")
    return value


def c1_on_burst(state, cons):
    state.fanfare = 150 if cons >= 1 else 0
    state.overflow = 0


def c2_on_health_change(state, cons, points, cap):
    total = state.fanfare + points * (3.5 if cons >= 2 else 1)
    if cons >= 2:
        state.overflow = min(400, state.overflow + max(0, total - cap))
    state.fanfare = min(cap, total)


def c4_on_trigger(request, effects, cons):
    if cons >= 4 and gate(character_input(request, FURINA.character_id).c4_ready, "Furina C4"):
        state = request.equipment_states.setdefault(FURINA.character_id, EquipmentState())
        if state.energy is None:
            raise ValueError("C4 requires explicit current energy")
        restored = min(4, 60 - state.energy)
        state.energy = min(60, state.energy + 4)
        if restored > 0:
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=FURINA.character_id,
                target_id=FURINA.character_id, amount=restored, reason='芙宁娜四命', applied=True))
        effects.state_events.append(
            StateEvent(source_id=FURINA.character_id, key="energy", operation="activate", amount=restored)
        )


def c6_on_skill(state, cons):
    state.c6_remaining = 6 if cons >= 6 else 0


def c6_after_hit(request, state, key):
    if not state.c6_remaining or key == "arkhe" or key == "plunge_collision":
        return False
    if not gate(character_input(request, FURINA.character_id).c6_ready, "Furina C6"):
        return False
    state.c6_remaining -= 1
    if state.alignment == "ousia":
        state.c6_healing_duration += 2.9
    return True
