"""Validated inputs and outputs for a single-hit damage calculation."""

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class Element(str, Enum):
    PYRO = "pyro"
    HYDRO = "hydro"
    ANEMO = "anemo"
    ELECTRO = "electro"
    DENDRO = "dendro"
    CRYO = "cryo"
    GEO = "geo"
    PHYSICAL = "physical"


class ScalingStat(str, Enum):
    ATTACK = "attack"
    HP = "hp"
    DEFENSE = "defense"


class Reaction(str, Enum):
    VAPORIZE = "vaporize"
    MELT = "melt"


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class StatBonus(StrictModel):
    """A reusable group of flat and percentage stat bonuses."""

    attack_percent: float = 0
    flat_attack: float = Field(default=0, ge=0)
    hp_percent: float = 0
    flat_hp: float = Field(default=0, ge=0)
    defense_percent: float = 0
    flat_defense: float = Field(default=0, ge=0)
    elemental_mastery: float = Field(default=0, ge=0)
    crit_rate: float = 0
    crit_damage: float = 0
    damage_bonus: float = 0
    elemental_damage_bonus: float = 0
    physical_damage_bonus: float = 0


class Weapon(StrictModel):
    name: str
    level: int = Field(default=90, ge=1, le=100)
    refinement: int = Field(default=1, ge=1, le=5)
    base_attack: float = Field(default=0, ge=0)
    secondary_stats: StatBonus = Field(default_factory=StatBonus)


class Artifact(StrictModel):
    slot: str
    set_name: Optional[str] = None
    main_stat: StatBonus = Field(default_factory=StatBonus)
    substats: List[StatBonus] = Field(default_factory=list)


class CharacterBuild(StrictModel):
    name: str = "Character"
    level: int = Field(default=90, ge=1, le=100)
    element: Element
    base_attack: float = Field(ge=0)
    base_hp: float = Field(ge=0)
    base_defense: float = Field(ge=0)
    attack_percent: float = Field(default=0, ge=-1)
    flat_attack: float = Field(default=0, ge=0)
    hp_percent: float = Field(default=0, ge=-1)
    flat_hp: float = Field(default=0, ge=0)
    defense_percent: float = Field(default=0, ge=-1)
    flat_defense: float = Field(default=0, ge=0)
    elemental_mastery: float = Field(default=0, ge=0)
    crit_rate: float = Field(default=0.05, ge=0)
    crit_damage: float = Field(default=0.5, ge=0)
    damage_bonus: float = 0
    elemental_damage_bonus: float = 0
    physical_damage_bonus: float = 0
    weapon: Optional[Weapon] = None
    artifacts: List[Artifact] = Field(default_factory=list)


class Skill(StrictModel):
    name: str
    scaling_stat: ScalingStat = ScalingStat.ATTACK
    multiplier: float = Field(ge=0, description="Skill multiplier, e.g. 2.5 for 250%")
    element: Element


class Buff(StrictModel):
    """Generic additive team modifier; percentage values use decimals."""

    name: str
    attack_percent: float = 0
    flat_attack: float = Field(default=0, ge=0)
    hp_percent: float = 0
    flat_hp: float = Field(default=0, ge=0)
    defense_percent: float = 0
    flat_defense: float = Field(default=0, ge=0)
    crit_rate: float = 0
    crit_damage: float = 0
    damage_bonus: float = 0
    elemental_damage_bonus: float = 0
    physical_damage_bonus: float = 0
    resistance_shred: float = 0
    defense_shred: float = Field(default=0, ge=0, le=1)
    reaction_bonus: float = 0


class Team(StrictModel):
    buffs: List[Buff] = Field(default_factory=list)


class Enemy(StrictModel):
    level: int = Field(default=90, ge=1, le=100)
    resistance: float = Field(default=0.1, ge=-1, le=10)


class SimulationRequest(StrictModel):
    character: CharacterBuild
    skill: Skill
    team: Team = Field(default_factory=Team)
    enemy: Enemy = Field(default_factory=Enemy)
    reaction: Optional[Reaction] = None


class DamageBreakdown(StrictModel):
    scaling_stat: ScalingStat
    scaling_stat_value: float
    skill_multiplier: float
    raw_damage: float
    damage_bonus_multiplier: float
    reaction_multiplier: float
    defense_multiplier: float
    resistance_multiplier: float


class DamageResult(StrictModel):
    non_critical: float
    critical: float
    expected: float
    effective_crit_rate: float
    effective_crit_damage: float
    breakdown: DamageBreakdown
