"""External combat inputs, engine-produced notifications and shared outputs."""
from typing import Annotated, Literal
from enka.enums.gi import Element
from pydantic import ConfigDict, Field, field_validator, model_validator
from .base import StrictModel, _parse_element
from gi_simulator.catalog.references import CharacterId
from .enums import Reaction
from .damage import DamageResult
from .healing import TargetHealingResult
from .health import HealthEvent
from .skill import Skill
from gi_simulator.skills.vodyanitsa.models import VortexEvent, StellarDamageEvent, StellarModifier


class ReactionEvent(StrictModel):
    kind: Literal['reaction'] = 'reaction'
    source_id: CharacterId
    reaction: Reaction
    elements: list[Element] = Field(min_length=2, max_length=3)
    nightsoul_blessing: bool = False

    @field_validator('elements', mode='before')
    @classmethod
    def parse_elements(cls, values):
        return [_parse_element(v) for v in values]

    @model_validator(mode='after')
    def check_elements(self):
        names = {e.name.lower() for e in self.elements}
        fixed = {Reaction.VAPORIZE: {'hydro', 'pyro'}, Reaction.MELT: {'cryo', 'pyro'},
                 Reaction.FREEZE: {'hydro', 'cryo'}, Reaction.ELECTRO_CHARGED: {'hydro', 'electro'},
                 Reaction.OVERLOADED: {'pyro', 'electro'}, Reaction.SUPERCONDUCT: {'cryo', 'electro'},
                 Reaction.BURNING: {'pyro', 'dendro'}, Reaction.BLOOM: {'hydro', 'dendro'},
                 Reaction.QUICKEN: {'electro', 'dendro'}, Reaction.AGGRAVATE: {'electro', 'dendro'},
                 Reaction.SPREAD: {'electro', 'dendro'}, Reaction.HYPERBLOOM: {'hydro', 'dendro', 'electro'},
                 Reaction.BURGEON: {'hydro', 'dendro', 'pyro'}}
        if len(names) != len(self.elements):
            raise ValueError('Reaction elements must be distinct')
        if self.reaction in fixed:
            valid = names == fixed[self.reaction]
        elif self.reaction in (Reaction.CRYSTALLIZE, Reaction.SWIRL, Reaction.STELLAR_SWIRL):
            base = 'geo' if self.reaction == Reaction.CRYSTALLIZE else 'anemo'
            valid = len(names) == 2 and base in names and bool(names & {'pyro', 'hydro', 'cryo', 'electro'})
        else:
            valid = False
        if not valid:
            raise ValueError('Elements do not match the reaction')
        return self


class NightsoulBurstEvent(StrictModel):
    kind: Literal['nightsoul_burst'] = 'nightsoul_burst'
    source_id: CharacterId


CombatEvent = Annotated[ReactionEvent | NightsoulBurstEvent | VortexEvent | StellarDamageEvent,
                        Field(discriminator='kind')]


class DamageResolvedEvent(StrictModel):
    """Engine-produced hit snapshot; not accepted as an external CombatEvent."""
    model_config = ConfigDict(frozen=True)
    source_id: CharacterId
    active_id: CharacterId
    hit_index: int  # Original zero-based primary component index, including misses.
    critical: bool
    skill: Skill
    result: DamageResult


class HealingResolvedEvent(StrictModel):
    """Engine-produced healing batch; not accepted as an external CombatEvent."""
    model_config = ConfigDict(frozen=True)
    source_id: CharacterId
    active_id: CharacterId
    healings: list[TargetHealingResult]
    health_events: list[HealthEvent] | None = None  # None means actual health is unknown.


class StateEvent(StrictModel):
    """Describes an activation, refresh, consumption or expiry; never advances time."""
    source_id: CharacterId
    key: str
    operation: Literal['activate', 'refresh', 'consume', 'clear']
    duration: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    amount: float | None = None
    target_id: CharacterId | None = None


class EnergyEvent(StrictModel):
    """Energy output; particle pickup and expected values do not mutate energy."""
    kind: Literal['particles', 'direct_energy', 'expected_energy']
    source_id: CharacterId
    target_id: CharacterId | None = None
    amount: float = Field(gt=0, allow_inf_nan=False)
    element: Literal['neutral'] | None = None
    reason: str
    cooldown: float | None = Field(default=None, gt=0)
    probability: float | None = Field(default=None, ge=0, le=1)
    applied: bool = False

    @model_validator(mode='after')
    def check_kind(self):
        if self.kind == 'particles':
            if self.target_id is not None or self.element != 'neutral':
                raise ValueError('Particles have an element and no assigned pickup target')
        elif self.target_id is None or self.element is not None:
            raise ValueError('Energy restoration requires a target and no particle element')
        if self.applied and self.kind != 'direct_energy':
            raise ValueError('Only actual direct energy can already be applied')
        return self


class CombatStatus(StrictModel):
    source_id: CharacterId
    target_id: CharacterId
    key: Literal['interruption_resistance']
    active: bool = True
