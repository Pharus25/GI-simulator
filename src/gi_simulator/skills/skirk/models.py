"""Skirk combat state data; independent of action execution."""
from typing import ClassVar, Literal
from pydantic import Field, model_validator
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.catalog.characters import CharacterIdentity, SKIRK
from gi_simulator.catalog.references import CharacterId
from .definition import SUBTLETY_CAP, RIFT_LIMIT, WITHER_CHARGES, C6_STACK_LIMIT


class SkirkState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = SKIRK
    source_id: CharacterId = SKIRK.character_id
    stance: Literal['normal', 'flash', 'hold'] = 'normal'
    subtlety: float = Field(default=0, ge=0, le=SUBTLETY_CAP, allow_inf_nan=False)
    void_rifts: int = Field(default=0, strict=True, ge=0, le=RIFT_LIMIT)
    crossing_sources: list[CharacterId] = Field(default_factory=list, max_length=3)
    wither_remaining: int = Field(default=0, strict=True, ge=0, le=WITHER_CHARGES)
    wither_rifts: int = Field(default=0, strict=True, ge=0, le=RIFT_LIMIT)
    wither_level: int = Field(default=10, strict=True, ge=1, le=15)
    c2_active: bool = False
    c6_stacks: int = Field(default=0, strict=True, ge=0, le=C6_STACK_LIMIT)

    @model_validator(mode='after')
    def check_sources(self):
        if len(set(self.crossing_sources)) != len(self.crossing_sources):
            raise ValueError('Death crossing sources must be unique')
        if self.source_id in self.crossing_sources:
            raise ValueError('Skirk cannot grant herself Death crossing')
        if self.stance != 'flash' and (self.wither_remaining or self.c2_active):
            raise ValueError('Wither and C2 attack window require flash stance')
        return self


class SkirkInputs(StrictModel):
    rift_created: bool = False
    c2_active_override: bool | None = None


class SkirkHitInputs(StrictModel):
    wither_ready: bool | None = None
    c6_ready: bool | None = None
