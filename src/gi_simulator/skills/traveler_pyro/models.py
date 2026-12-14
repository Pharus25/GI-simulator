"""旅行者（火）的持久状态与显式输入。"""
from typing import ClassVar, Literal

from pydantic import Field

from gi_simulator.catalog.characters import CharacterIdentity, TRAVELERPYRO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

ThresholdKind = Literal['blazing', 'scorching']


class TravelerPyroState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = TRAVELERPYRO
    source_id: CharacterId = TRAVELERPYRO.character_id
    blessing: bool = False
    nightsoul: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
    threshold: ThresholdKind | None = None
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    scorching_ready: bool = True
    a4_reaction_ready: bool = True
    c2_active: bool = False
    c2_activations: int = Field(default=0, strict=True, ge=0, le=2)
    c4_active: bool = False
    battle_managed: bool = False


class TravelerPyroInputs(StrictModel):
    scorching_ready: bool = True
    a4_reaction_ready: bool = True
