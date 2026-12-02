"""Reaction capabilities, scoped modifiers and standalone formula I/O."""
from typing import Annotated, Literal
from enka.enums.gi import Element
from pydantic import Field, field_validator, model_validator, model_serializer
from .base import StrictModel, parse_element, percent_to_ratio
from .enums import Reaction
from .trace import BuffUsage, BuffOrigin
from gi_simulator.catalog.references import CharacterId
from gi_simulator.data.reaction_rules import REACTIONS, VARIANTS, RULES_VERSION

Finite = Annotated[float, Field(allow_inf_nan=False)]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]
Origin = Literal['direct', 'indirect']


class ReactionModifier(StrictModel):
    """Empty selectors match all reactions; percentage inputs use Buff units."""
    name: str = ''
    origin: BuffOrigin | None = None
    timing: Literal['dynamic', 'snapshot'] = 'dynamic'
    reactions: set[Reaction] = Field(default_factory=set)
    origins: set[Origin] = Field(default_factory=set)
    elements: set[Element] = Field(default_factory=set)
    damage_bonus: Finite = 0
    base_damage_bonus: Finite = 0
    additive_base_damage: Nonnegative = 0
    # 最后加算的固定伤害（gcsim FlatDmg）：在擢升、抗性之前，但在星反应倍率之后加算，不随反应倍率放大。
    flat_damage: Nonnegative = 0
    crit_rate: Finite = 0
    crit_damage: Finite = 0
    elevation: Finite = 0
    allow_crit: bool = False
    fixed_crit_rate: Nonnegative | None = None
    fixed_crit_damage: Nonnegative | None = None

    @field_validator('damage_bonus', 'base_damage_bonus', 'crit_rate', 'crit_damage', 'elevation', mode='before')
    @classmethod
    def percentages(cls, value):
        return percent_to_ratio(value)

    @field_validator('fixed_crit_rate', 'fixed_crit_damage', mode='before')
    @classmethod
    def optional_percentages(cls, value):
        return None if value is None else percent_to_ratio(value)

    @field_validator('elements', mode='before')
    @classmethod
    def element_names(cls, values):
        return {parse_element(v) for v in values}

    def matches(self, reaction, origin, element):
        return ((not self.reactions or reaction in self.reactions)
                and (not self.origins or origin in self.origins)
                and (not self.elements or element in self.elements))


class ReactionContext(StrictModel):
    """Explicit capabilities, not inferred from a character's element."""
    enabled_variants: set[Reaction] = Field(default_factory=set)
    moonsign_level: int = Field(default=0, ge=0, le=2, strict=True)
    moonsign_members: set[CharacterId] = Field(default_factory=set)
    radiance: dict[CharacterId, set[Reaction]] = Field(default_factory=dict)
    verdant_dew: int = Field(default=0, ge=0, le=3, strict=True)
    # 山月草露（哥伦比娅突破四）：与草露分开计数，消耗时先用草露。
    moonridge_dew: int = Field(default=0, ge=0, le=3, strict=True)

    @property
    def dew(self) -> int:
        """可消耗的草露总数（草露 + 山月草露）。"""
        return self.verdant_dew + self.moonridge_dew

    @model_validator(mode='after')
    def capabilities(self):
        if self.enabled_variants - VARIANTS:
            raise ValueError('enabled_variants must contain lunar or stellar reactions')
        if any(v - {Reaction.STELLAR_SWIRL, Reaction.STELLAR_CONDUCT} for v in self.radiance.values()):
            raise ValueError('Radiance supports only stellar reactions')
        return self


class ReactionContributor(StrictModel):
    """Resolved stat snapshot. CRIT and resistance are ratios, not percentages."""
    source_id: CharacterId
    level: int = Field(default=90, ge=1, le=100, strict=True)
    mastery: Nonnegative = 0
    base_damage: Nonnegative = 0
    crit_rate: Finite = 0
    crit_damage: Nonnegative = 0
    resistance: Finite = .1
    amplifying_multiplier: Nonnegative = 1
    modifiers: list[ReactionModifier] = Field(default_factory=list)
    buff_usages: list[BuffUsage] | None = None
    scaling_stat: str | None = None


class ReactionDamageRequest(StrictModel):
    reaction: Reaction
    element: Element
    origin: Origin = 'indirect'
    contributors: list[ReactionContributor] = Field(min_length=1, max_length=4)
    coefficient: Nonnegative | None = None
    amplifying_multiplier: Nonnegative = 1
    # 反应伤害的来源变体（如 'bountiful' 表示丰穰之核）；供角色与装备区分同类反应。
    variant: str | None = None

    @model_serializer(mode='wrap', when_used='json')
    def serialize_input_units(self, handler):
        from gi_simulator.battle.serialization import input_units
        return input_units(self, handler(self))

    @field_validator('element', mode='before')
    @classmethod
    def element_name(cls, value):
        return parse_element(value)

    @model_validator(mode='after')
    def supported_damage(self):
        rule = REACTIONS[self.reaction]
        if rule.family in ('amplifying', 'additive', 'state', 'shield'):
            raise ValueError('This reaction does not produce standalone reaction damage')
        if self.origin == 'direct' and self.reaction not in VARIANTS:
            raise ValueError('Direct reaction damage requires a lunar or stellar type')
        if self.origin == 'indirect' and self.reaction in (Reaction.LUNAR_BLOOM, Reaction.STELLAR_CONDUCT):
            raise ValueError('This reaction only deals direct damage through character abilities')
        if (self.origin == 'direct' or rule.family == 'transformative') and len(self.contributors) != 1:
            raise ValueError('Direct and transformative damage require one owner')
        if len({c.source_id for c in self.contributors}) != len(self.contributors):
            raise ValueError('Reaction contributors must be unique')
        allowed = {'cryo', 'anemo'} if self.reaction == Reaction.STELLAR_SWIRL else (
            {'cryo', 'electro'} if self.reaction == Reaction.STELLAR_CONDUCT else (
                {'hydro', 'pyro', 'cryo', 'electro'} if self.reaction == Reaction.SWIRL else {rule.element}))
        if self.element.name.lower() not in allowed:
            raise ValueError('Damage element does not match reaction')
        return self


class ReactionContribution(StrictModel):
    source_id: CharacterId
    non_critical: float
    critical: float
    crit_rate: float
    crit_damage: float
    base_damage: float
    mastery_bonus: float
    resistance_multiplier: float
    modifiers: dict[str, float] = Field(default_factory=dict)
    buff_usages: list[BuffUsage] | None = None


class ReactionDamageBreakdown(StrictModel):
    rules_version: str = RULES_VERSION
    reaction: Reaction
    origin: Origin
    element: Element
    reaction_multiplier: float
    amplifying_multiplier: float = 1
    weights: list[float]
    variant: str | None = None


class ReactionDamageResult(StrictModel):
    non_critical: float
    critical: float
    expected: float
    effective_crit_rate: float
    effective_crit_damage: float
    breakdown: ReactionDamageBreakdown
    contributions: list[ReactionContribution]
    amount: float | None = None
    critical_hit: bool = False
    attribution: dict[int, float] = Field(default_factory=dict)


class ReactionDamageResolvedEvent(StrictModel):
    source_id: CharacterId
    result: ReactionDamageResult


class ReactionStateEvent(StrictModel):
    """Internal lifecycle notification, dispatched through character hooks."""
    kind: Literal['vortex_created', 'vortex_detonated', 'radiance_entered', 'moondrift_created', 'moondrift_harmony']
    source_id: CharacterId
    reaction: Reaction
    duration_frames: int = Field(default=0, ge=0)
