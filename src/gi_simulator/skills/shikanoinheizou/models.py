"""鹿野院平藏的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, SHIKANOINHEIZOU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class ShikanoinheizouState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = SHIKANOINHEIZOU
    source_id: CharacterId = SHIKANOINHEIZOU.character_id
    declension_stacks: int = Field(default=0, strict=True, ge=0, le=4)
    burst_c4_energy_gained: float = Field(default=0.0, ge=0.0, le=13.5)


class ShikanoinheizouInputs(StrictModel):
    hold: bool = False
    declension_stacks: int | None = Field(default=None, strict=True, ge=0, le=4)


class ShikanoinheizouHitInputs(StrictModel):
    iris_element: Literal['pyro', 'hydro', 'electro', 'cryo'] | None = None
