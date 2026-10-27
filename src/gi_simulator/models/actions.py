"""Stateless action requests, effect descriptions and calculation results."""
from typing import Literal

from pydantic import Field, model_validator

from enka.models.gi import Character

from .base import StrictModel
from .buffs import Buff
from .damage import DamageResult
from .enemy import Enemy
from .enums import Reaction
from .skill import Skill
from .healing import Healing, HealingResult
from .artifacts import ArtifactBuild, validate_artifact_target
from .weapons import WeaponBuild, validate_weapon_target
from .constellations import (
    ConstellationContext, ConstellationLevel, ConstellationResult, LevelMode,
    constellation_level,
)


class SkillAction(StrictModel):
    level_mode: LevelMode = 'base'
    character_key: str
    character_id: int
    key: str
    level: int = Field(default=10, ge=1, le=15, strict=True)


class AppliedEffect(StrictModel):
    """An active modifier; same source/effect/target replaces the previous instance."""
    effect_id: str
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


class ActionRequest(StrictModel):
    action: SkillAction | Skill
    constellation_context: ConstellationContext | None = None
    party: list[PartyMember] = Field(min_length=1, max_length=4)
    caster_index: int = Field(default=0, ge=0, strict=True)
    active_index: int = Field(default=0, ge=0, strict=True)
    enemy: Enemy = Field(default_factory=Enemy)
    enemy_buffs: list[Buff | AppliedEffect] = Field(default_factory=list)
    hit: bool = True
    reaction: Reaction | None = None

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
    healing: Healing
    target: Literal['party', 'active', 'caster']


class PeriodicEffect(StrictModel):
    """Describes a follow-up; callers decide when to evaluate its action."""
    effect_id: str
    source_id: int
    name: str
    target: Literal['enemy', 'active', 'party', 'caster']
    duration: float = Field(gt=0, allow_inf_nan=False)
    interval: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    action: SkillAction


class ActionEffects(StrictModel):
    """Resolved role rules, consumed by the generic action calculator."""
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
    buff_log: list[str] = Field(default_factory=list)
    constellations: ConstellationResult | None = None
    damages: list[DamageResult] = Field(default_factory=list)
    healings: list[TargetHealingResult] = Field(default_factory=list)
    applied_effects: list[AppliedEffect] = Field(default_factory=list)
    periodic_effects: list[PeriodicEffect] = Field(default_factory=list)
