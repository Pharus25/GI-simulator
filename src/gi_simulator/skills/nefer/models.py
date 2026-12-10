"""奈芙尔的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, NEFER
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class NeferState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = NEFER
    source_id: CharacterId = NEFER.character_id
    shadow_dance: bool = False
    phantasm_charges: int = Field(default=0, strict=True, ge=0, le=3)
    veil_stacks: int = Field(default=0, strict=True, ge=0, le=5)
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_veil_stacks: int = Field(default=0, strict=True, ge=0, le=5)


class NeferInputs(StrictModel):
    absorbed_seeds: int = Field(default=0, strict=True, ge=0)
    phantasm: bool = False
