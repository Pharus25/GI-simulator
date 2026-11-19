from typing import ClassVar, Literal
from pydantic import Field, model_validator
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.catalog.characters import CharacterIdentity, VODYANITSA
from gi_simulator.catalog.references import CharacterId

from .definition import LEAD_CHARGES, CHORUS_CHARGES, C4_MAX_LAYERS


class VortexEvent(StrictModel):
    kind: Literal['vortex_created', 'vortex_detonated', 'radiance_entered', 'starlight_created']
    source_id: CharacterId


class StellarDamageEvent(StrictModel):
    """External base reaction damage, before Vodyanitsa's modifiers."""
    kind: Literal['stellar_damage'] = 'stellar_damage'
    source_id: CharacterId
    base_damage: float = Field(ge=0, allow_inf_nan=False)


class StellarModifier(StrictModel):
    """Ratios, not percentages; the external reaction formula applies them."""
    source_id: CharacterId
    base_damage: float
    additive_base_damage: float = 0
    crit_damage_bonus: float = 0
    elevation: float = 0
    anemo_resistance_shred: float = 0


class VodyanitsaState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = VODYANITSA
    source_id: CharacterId = VODYANITSA.character_id
    song_active: bool = False
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    lead_remaining: int = Field(default=0, ge=0, le=LEAD_CHARGES, strict=True)
    chorus_remaining: int = Field(default=0, ge=0, le=CHORUS_CHARGES, strict=True)
    starlight_present: bool = False
    vortex_present: bool = False
    vortex_afterglow: bool = False
    c2_active: bool = False
    c4_layers: list[int] = Field(default_factory=list, max_length=C4_MAX_LAYERS)
    next_layer_id: int = Field(default=1, ge=1, strict=True)

    @model_validator(mode='after')
    def layers_unique(self):
        if len(set(self.c4_layers)) != len(self.c4_layers) or any(type(i) is not int or i < 1 or i >= self.next_layer_id for i in self.c4_layers):
            raise ValueError('C4 layers require distinct positive IDs below next_layer_id')
        return self


class VodyanitsaReport(StrictModel):
    stellar_modifiers: list[StellarModifier] = Field(default_factory=list)
