"""Small hook contract shared by independent equipment implementations."""
from dataclasses import dataclass, field
from enka.models.gi import Character
from gi_simulator.models import ArtifactBuild, WeaponBuild, Buff, AppliedEffect
from gi_simulator.equipment.models import EquipmentState, AzurelightState, FinaleState, GoldenTroupeState
from gi_simulator.models.combat_state import StateEvent


@dataclass(frozen=True)
class EquipmentContext:
    character: Character
    weapon: WeaponBuild | None = None
    artifacts: ArtifactBuild | None = None
    state: EquipmentState = field(default_factory=EquipmentState)
    off_field: bool = False
    damage_type: str | None = None


@dataclass(frozen=True)
class StateChange:
    source_id: int
    state: AzurelightState | FinaleState | GoldenTroupeState


@dataclass
class EquipmentEffects:
    """Descriptions only; the engine applies changes to its owned request copy."""
    state_changes: list[StateChange] = field(default_factory=list)
    state_events: list[StateEvent] = field(default_factory=list)
    applied_effects: list[AppliedEffect] = field(default_factory=list)

    def extend(self, other):
        self.state_changes.extend(other.state_changes)
        self.state_events.extend(other.state_events)
        self.applied_effects.extend(other.applied_effects)


class EquipmentEffect:
    """Override only relevant hooks. Hooks must not mutate the context/request."""
    def collect_buffs(self, context: EquipmentContext) -> list[Buff]:
        return []

    def on_cast(self, context, request) -> EquipmentEffects:
        return EquipmentEffects()

    def after_damage(self, context, skill, result) -> EquipmentEffects:
        return EquipmentEffects()

    def after_healing(self, context, request, healings) -> EquipmentEffects:
        return EquipmentEffects()

    def on_switch(self, context, *, entering: bool) -> EquipmentEffects:
        return EquipmentEffects()

    def on_health_events(self, request, index, events, effects):
        """Observe one simultaneous health batch; default has no effects."""
        return None
