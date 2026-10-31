"""Stateless action requests, effect descriptions and calculation results."""
from typing import Literal

from pydantic import Field, model_validator

from enka.models.gi import Character

from .base import StrictModel
from .health import HealthState, HealthEvent
from gi_simulator.skills.furina.models import FurinaState, FurinaTriggers
from gi_simulator.equipment.models import SplendorTriggers
from .buffs import Buff
from gi_simulator.equipment.models import EquipmentState
from gi_simulator.skills.skirk.models import SkirkState
from gi_simulator.skills.vodyanitsa.models import VodyanitsaState, StellarModifier
from .events import CombatEvent, CombatStatus, StateEvent, EnergyEvent
from .damage import DamageResult
from .enemy import Enemy
from .enums import AmplifyingReaction
from .skill import Skill
from .healing import Healing, HealingResult
from .artifacts import ArtifactBuild, validate_artifact_target
from .weapons import WeaponBuild, validate_weapon_target
from .constellations import (
    ConstellationContext, ConstellationLevel, ConstellationResult, LevelMode,
    constellation_level,
)


class HitContext(StrictModel):
    """Explicit confirmation of hit and timing gates, one entry per damage component."""
    hit: bool = True
    critical: bool = False
    favonius_ready: bool | None = None
    favonius_proc: bool | None = None
    tenacity_ready: bool | None = None
    wither_ready: bool | None = None
    c6_ready: bool | None = None


class SkillAction(StrictModel):
    level_mode: LevelMode = 'base'
    character_key: str
    character_id: int
    key: str
    level: int = Field(default=10, ge=1, le=15, strict=True)


class AppliedEffect(StrictModel):
    """An active modifier; same source/effect/target replaces the previous instance."""
    effect_id: str
    exclusive_group: str | None = None
    strength: float = Field(default=0, ge=0, allow_inf_nan=False)
    source_id: int
    target: Literal['enemy', 'member']
    target_index: int | None = Field(default=None, ge=0, strict=True)
    duration: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    buff: Buff

    @model_validator(mode='after')
    def validate_target(self):
        if (self.target == 'member') != (self.target_index is not None):
            raise ValueError('Member effects require target_index; enemy effects must omit it')
        return self

    @property
    def identity(self) -> tuple:
        return self.source_id, self.effect_id, self.target, self.target_index


class PartyMember(StrictModel):
    constellation: ConstellationLevel | None = None
    character: Character
    artifacts: ArtifactBuild | None = None
    weapon: WeaponBuild | None = None
    buffs: list[Buff | AppliedEffect] = Field(default_factory=list)

    @model_validator(mode='after')
    def check_equipment(self):
        constellation_level(self.character, self.constellation)
        validate_artifact_target(self.character, self.artifacts)
        validate_weapon_target(self.character, self.weapon)
        return self


class FollowupAction(StrictModel):
    source_id: int
    skill: Skill
    reason: str
    phase: Literal['before_new_effects', 'after_cast', 'after_hit']
    # Only the triggering action's new C2 window is excluded. This is not a stat snapshot.
    c2_active_override: bool | None = None


class ActionRequest(StrictModel):
    health_states: dict[int, HealthState] = Field(default_factory=dict)
    furina_triggers: FurinaTriggers = Field(default_factory=FurinaTriggers)
    splendor_triggers: dict[int, SplendorTriggers] = Field(default_factory=dict)
    character_states: dict[int, SkirkState | FurinaState | VodyanitsaState] = Field(default_factory=dict)
    combat_events: list[CombatEvent] = Field(default_factory=list)
    equipment_states: dict[int, EquipmentState] = Field(default_factory=dict)
    hit_contexts: list[HitContext] | None = None
    cast_type: Literal['skill', 'burst'] | None = None
    followup: FollowupAction | None = None
    rift_created: bool = False  # Caller confirms a qualifying reaction and the 2.5s gate.
    incoming_damage: float | None = Field(default=None, ge=0, allow_inf_nan=False)

    action: SkillAction | Skill
    constellation_context: ConstellationContext | None = None
    party: list[PartyMember] = Field(min_length=1, max_length=4)
    caster_index: int = Field(default=0, ge=0, strict=True)
    active_index: int = Field(default=0, ge=0, strict=True)
    enemy: Enemy = Field(default_factory=Enemy)
    enemy_buffs: list[Buff | AppliedEffect] = Field(default_factory=list)
    hit: bool = True
    reaction: AmplifyingReaction | None = None

    @model_validator(mode='after')
    def validate_context(self):
        # Also called by execution helpers because list mutations bypass assignment validation.
        if isinstance(self.action, SkillAction):
            SkillAction.model_validate(self.action.model_dump())
        if not 1 <= len(self.party) <= 4:
            raise ValueError('Party must contain 1 to 4 members')
        if not 0 <= self.caster_index < len(self.party) or not 0 <= self.active_index < len(self.party):
            raise ValueError('Caster and active indices must refer to party members')
        ids = [member.character.id for member in self.party]
        if len(set(ids)) != len(ids):
            raise ValueError('Party cannot contain duplicate characters')
        for event in self.combat_events:
            type(event).model_validate(event.model_dump())
            if event.source_id not in ids:
                raise ValueError('Combat event source must belong to the party')
        for identity, state in self.character_states.items():
            type(state).model_validate(state.model_dump())
            if identity != state.source_id or identity not in ids:
                raise ValueError('Character state source must belong to the party')
            for source in (state.crossing_sources if isinstance(state, SkirkState) else []):
                member = next((m for m in self.party if m.character.id == source), None)
                if member is None or member.character.element.name not in ('HYDRO', 'CRYO'):
                    raise ValueError('Death crossing requires a Hydro/Cryo teammate source')
        for identity, state in self.health_states.items():
            if identity not in ids:
                raise ValueError('Health source must belong to party')
            HealthState.model_validate(state.model_dump())
        for identity, state in self.equipment_states.items():
            EquipmentState.model_validate(state.model_dump())
            if identity not in ids:
                raise ValueError('Equipment state source must belong to the party')
            if identity in (10000089, 10000140) and state.energy is not None and state.energy > 60:
                raise ValueError('Character energy exceeds maximum 60')
            if identity == 10000114 and state.energy not in (None, 0):
                raise ValueError('Skirk elemental energy is zero; subtlety is a separate resource')
        if self.hit_contexts is not None:
            for context in self.hit_contexts:
                HitContext.model_validate(context.model_dump())
        if self.followup is not None:
            if not isinstance(self.action, Skill) or self.followup.skill != self.action or self.followup.source_id != ids[self.caster_index]:
                raise ValueError('Follow-up must match its source and skill')
        if isinstance(self.action, SkillAction) and ids[self.caster_index] != self.action.character_id:
            raise ValueError('Action does not belong to the selected caster')
        if self.constellation_context is not None:
            ConstellationContext.model_validate(self.constellation_context.model_dump())
            if self.constellation_context.source_id not in ids:
                raise ValueError('Constellation source must belong to the party')
        for index, member in enumerate(self.party):
            member.check_equipment()
            for buff in member.buffs:
                if isinstance(buff, AppliedEffect):
                    if buff.target != 'member' or buff.target_index != index:
                        raise ValueError('Effect is attached to the wrong party member')
        for buff in self.enemy_buffs:
            if isinstance(buff, AppliedEffect) and buff.target != 'enemy':
                raise ValueError('Only enemy effects belong in enemy_buffs')
        return self


class HealingEffect(StrictModel):
    scaling_owner: Literal['caster', 'target'] = 'caster'
    healing: Healing
    target: Literal['party', 'active', 'caster']


class PeriodicEffect(StrictModel):
    """Describes a follow-up; callers decide when to evaluate its action."""
    effect_id: str
    source_id: int
    name: str
    target: Literal['enemy', 'active', 'party', 'caster']
    duration: float = Field(gt=0, allow_inf_nan=False)
    interval_multiplier: float = Field(default=1, gt=0, allow_inf_nan=False)
    interval: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    action: SkillAction


class ActionEffects(StrictModel):
    """Resolved role rules, consumed by the generic action calculator."""
    followups: list[FollowupAction] = Field(default_factory=list)
    energy_events: list[EnergyEvent] = Field(default_factory=list)
    stellar_modifiers: list[StellarModifier] = Field(default_factory=list)
    combat_statuses: list[CombatStatus] = Field(default_factory=list)
    state_events: list[StateEvent] = Field(default_factory=list)
    incoming_damage_multiplier: float = 1
    resource_multiplier: float = 0
    damages: list[Skill] = Field(default_factory=list)
    healings: list[HealingEffect] = Field(default_factory=list)
    applied_effects: list[AppliedEffect] = Field(default_factory=list)
    periodic_effects: list[PeriodicEffect] = Field(default_factory=list)
    immediate_effects: list[AppliedEffect] = Field(default_factory=list)
    healing_multiplier: float = 1
    constellations: ConstellationResult | None = None


class TargetHealingResult(StrictModel):
    target_index: int
    target_id: int
    healing: HealingResult


class ActionResult(StrictModel):
    energy_events: list[EnergyEvent] = Field(default_factory=list)
    stellar_modifiers: list[StellarModifier] = Field(default_factory=list)
    combat_statuses: list[CombatStatus] = Field(default_factory=list)
    health_states: dict[int, HealthState] = Field(default_factory=dict)
    health_events: list[HealthEvent] = Field(default_factory=list)
    character_states: dict[int, SkirkState | FurinaState | VodyanitsaState] = Field(default_factory=dict)
    equipment_states: dict[int, EquipmentState] = Field(default_factory=dict)
    followups: list[FollowupAction] = Field(default_factory=list)
    state_events: list[StateEvent] = Field(default_factory=list)
    incoming_damage_multiplier: float = 1
    incoming_damage_after_reduction: float | None = None

    buff_log: list[str] = Field(default_factory=list)
    constellations: ConstellationResult | None = None
    damages: list[DamageResult] = Field(default_factory=list)
    healings: list[TargetHealingResult] = Field(default_factory=list)
    applied_effects: list[AppliedEffect] = Field(default_factory=list)
    periodic_effects: list[PeriodicEffect] = Field(default_factory=list)
