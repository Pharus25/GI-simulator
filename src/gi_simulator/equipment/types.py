"""Small hook contract shared by independent equipment implementations."""
from dataclasses import dataclass, field
from enka.models.gi import Character
from gi_simulator.models import ArtifactBuild, WeaponBuild, Buff, AppliedEffect
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.models.base import StrictModel
from gi_simulator.models.events import EnergyEvent
from gi_simulator.models.events import ShieldEvent, StateEvent
from gi_simulator.models.health import HealthChange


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
    key: str
    state: StrictModel


@dataclass(frozen=True)
class InputChange:
    source_id: int
    key: str
    value: StrictModel


@dataclass
class EquipmentEffects:
    """Descriptions only; the engine applies changes to its owned request copy."""
    state_changes: list[StateChange] = field(default_factory=list)
    input_changes: list[InputChange] = field(default_factory=list)
    state_events: list[StateEvent] = field(default_factory=list)
    applied_effects: list[AppliedEffect] = field(default_factory=list)
    energy_events: list[EnergyEvent] = field(default_factory=list)
    # 生命值或生命之契变化（如赤月之形赋予生命之契）；须先初始化生命值，否则跳过。
    health_changes: list[HealthChange] = field(default_factory=list)
    # 装备产生的护盾等通知；与角色的 ``ActionEffects.emitted_events`` 一样在当帧（按帧）或动作结束（显式）分发。
    emitted_events: list[ShieldEvent] = field(default_factory=list)

    def extend(self, other):
        self.state_changes.extend(other.state_changes)
        self.input_changes.extend(other.input_changes)
        self.state_events.extend(other.state_events)
        self.applied_effects.extend(other.applied_effects)
        self.energy_events.extend(other.energy_events)
        self.health_changes.extend(other.health_changes)
        self.emitted_events.extend(other.emitted_events)


@dataclass
class HitModifier:
    """A party member's equipment changing another member's current hit (for example Song of Days Past)."""
    additive_base_damage: float = 0
    usages: list = field(default_factory=list)  # BuffUsage entries for the damage log
    effects: EquipmentEffects = field(default_factory=EquipmentEffects)  # applied before this hit's damage


class EquipmentEffect:
    """Override only relevant hooks. Hooks must not mutate the context/request."""
    def collect_buffs(self, context: EquipmentContext) -> list[Buff]:
        return []

    def hit_buffs(self, context, request, skill, hit_context) -> list[Buff]:
        """Read-only buffs for the holder's current hit (e.g. enemy-aura conditions in ``hit_context``)."""
        return []

    def party_hit(self, context, request, skill, hit_context) -> 'HitModifier | None':
        """Called for every party member's hit (``request.caster_index`` is the attacker); may consume state."""
        return None

    def party_buffs(self, context, request, index) -> list[Buff]:
        """Read-only buffs this holder's equipment grants party member ``index`` (e.g. the active one)."""
        return []

    def prepare_reaction_damage(self, context, request, damage):
        """Return per-contributor scoped modifiers without mutating inputs."""
        return {}

    def on_reaction_damage(self, context, request, event) -> EquipmentEffects:
        return EquipmentEffects()

    def on_cast(self, context, request) -> EquipmentEffects:
        return EquipmentEffects()

    def on_party_cast(self, context, request) -> EquipmentEffects:
        """Called for every party member's equipment when any member starts an action (``request.caster_index`` is
        the caster), after the caster's ``on_cast``; e.g. a teammate's Elemental Skill cast. Both hooks read the state
        from before the cast, so one effect should implement only one of them."""
        return EquipmentEffects()

    def after_damage(self, context, skill, result) -> EquipmentEffects:
        return EquipmentEffects()

    def on_hit(self, context, request, skill, result, hit_context) -> EquipmentEffects:
        return EquipmentEffects()

    def on_enemy_defeat(self, context, request) -> EquipmentEffects:
        """The holder defeated an enemy whose HP just reached 0. Explicit ``enemy_defeated`` inputs still work when HP is unset."""
        return EquipmentEffects()

    def on_transition(self, context, request, next_active_index) -> EquipmentEffects:
        return EquipmentEffects()

    def on_event(self, context, request, event) -> EquipmentEffects:
        return EquipmentEffects()

    def after_healing(self, context, request, healings) -> EquipmentEffects:
        return EquipmentEffects()

    def on_switch(self, context, *, entering: bool) -> EquipmentEffects:
        return EquipmentEffects()

    def on_health_events(self, context, request, events) -> EquipmentEffects:
        return EquipmentEffects()

    def incoming_damage_multiplier(self, context, request) -> float:
        """Read-only: factor on the damage the holder is about to take (``request.incoming_damage``), before shields;
        e.g. 1.03 for "takes 3% more DMG". State changes caused by the hit belong in ``on_health_events``."""
        return 1

    def resistance_bonus(self, context, request) -> dict[str, float]:
        """Read-only: the holder's own RES increase in percent points by element (``'physical'`` for Physical RES),
        e.g. ``{'pyro': 40}``. The engine adds every source up and turns the total into a factor on
        ``request.incoming_damage`` of ``request.incoming_element`` (same curve as enemy RES; the holder's base RES is
        taken as 0%)."""
        return {}

    def on_party_damage(self, context, request, event) -> EquipmentEffects:
        return EquipmentEffects()

    def on_party_healing(self, context, request, event) -> EquipmentEffects:
        return EquipmentEffects()

    hook_order: dict[str, int] = {}
