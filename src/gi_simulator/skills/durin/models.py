"""杜林的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, DURIN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import A4_MAX_STACKS, DEFAULT_BURST_TRAVEL


class DurinState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = DURIN
    source_id: CharacterId = DURIN.character_id

    essential_transformation: bool = Field(default=False, strict=True)
    form: Literal['white', 'black'] | None = None
    burst_mode: Literal['white', 'black'] | None = None
    a4_stacks: int = Field(default=0, strict=True, ge=0, le=A4_MAX_STACKS)
    c1_party_stacks: dict[int, int] = Field(default_factory=dict)
    energy_icd_active: bool = Field(default=False, strict=True)
    c2_window_active: bool = Field(default=False, strict=True)
    burst_travel: int = Field(default=DEFAULT_BURST_TRAVEL, strict=True, ge=0)


class DurinInputs(StrictModel):
    grant_skill_energy: bool = True


class DurinHitInputs(StrictModel):
    c4_free_c1: bool = False
