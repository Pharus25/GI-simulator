"""Explicit combat observations. These events never advance time or infer auras."""
from typing import Annotated, Literal
from enka.enums.gi import Element
from pydantic import Field, field_validator, model_validator
from .base import StrictModel, _parse_element


class ReactionEvent(StrictModel):
    kind: Literal['reaction'] = 'reaction'
    source_id: int
    reaction: Literal['vaporize', 'melt', 'freeze', 'electro_charged', 'overloaded',
                      'superconduct', 'swirl', 'crystallize', 'burning', 'bloom',
                      'quicken', 'aggravate', 'spread', 'hyperbloom', 'burgeon', 'stellar_swirl']
    elements: list[Element] = Field(min_length=2, max_length=3)
    nightsoul_blessing: bool = False

    @field_validator('elements', mode='before')
    @classmethod
    def parse_elements(cls, values):
        return [_parse_element(v) for v in values]

    @model_validator(mode='after')
    def check_elements(self):
        names = {e.name.lower() for e in self.elements}
        fixed = {'vaporize': {'hydro', 'pyro'}, 'melt': {'cryo', 'pyro'},
                 'freeze': {'hydro', 'cryo'}, 'electro_charged': {'hydro', 'electro'},
                 'overloaded': {'pyro', 'electro'}, 'superconduct': {'cryo', 'electro'},
                 'burning': {'pyro', 'dendro'}, 'bloom': {'hydro', 'dendro'},
                 'quicken': {'electro', 'dendro'}, 'aggravate': {'electro', 'dendro'},
                 'spread': {'electro', 'dendro'}, 'hyperbloom': {'hydro', 'dendro', 'electro'},
                 'burgeon': {'hydro', 'dendro', 'pyro'}}
        if len(names) != len(self.elements):
            raise ValueError('Reaction elements must be distinct')
        if self.reaction in fixed:
            valid = names == fixed[self.reaction]
        else:
            base = 'geo' if self.reaction == 'crystallize' else 'anemo'
            valid = len(names) == 2 and base in names and bool(names & {'pyro', 'hydro', 'cryo', 'electro'})
        if not valid:
            raise ValueError('Elements do not match the reaction')
        return self


class NightsoulBurstEvent(StrictModel):
    kind: Literal['nightsoul_burst'] = 'nightsoul_burst'
    source_id: int


class VortexEvent(StrictModel):
    kind: Literal['vortex_created', 'vortex_detonated', 'radiance_entered', 'starlight_created']
    source_id: int


class StellarDamageEvent(StrictModel):
    """Base reaction damage is external, before this character's modifiers."""
    kind: Literal['stellar_damage'] = 'stellar_damage'
    source_id: int
    base_damage: float = Field(ge=0, allow_inf_nan=False)


CombatEvent = Annotated[ReactionEvent | NightsoulBurstEvent | VortexEvent | StellarDamageEvent,
                        Field(discriminator='kind')]


class EnergyEvent(StrictModel):
    kind: Literal['particles', 'direct_energy']
    source_id: int
    target_id: int | None = None
    amount: float = Field(gt=0, allow_inf_nan=False)
    element: Literal['neutral'] | None = None
    reason: str
    cooldown: float | None = Field(default=None, gt=0)
    probability: float | None = Field(default=None, ge=0, le=1)


class StellarModifier(StrictModel):
    """Ratios, not percentages. No defense, resistance or crit is applied here."""
    source_id: int
    base_damage: float
    additive_base_damage: float = 0
    crit_damage_bonus: float = 0
    elevation: float = 0
    anemo_resistance_shred: float = 0


class CombatStatus(StrictModel):
    source_id: int
    target_id: int
    key: Literal['interruption_resistance']
    active: bool = True
