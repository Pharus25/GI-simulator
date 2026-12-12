"""绮良良的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, KIRARA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel


class KiraraState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = KIRARA
    source_id: CharacterId = KIRARA.character_id
    a1_stacks: int = Field(default=0, strict=True, ge=0, le=3)
    parcel_active: bool = Field(default=False, strict=True)
    cardamoms: int = Field(default=0, strict=True, ge=0, le=10)


class KiraraInputs(StrictModel):
    defer_shield: bool = False
    a1_stacks: int | None = Field(default=None, strict=True, ge=0, le=3)
    c2_target_indices: tuple[int, ...] = ()
    cardamom_hits: int | None = Field(default=None, strict=True, ge=0, le=10)
