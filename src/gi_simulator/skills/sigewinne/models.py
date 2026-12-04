"""希格雯：持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, SIGEWINNE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class SigewinneState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = SIGEWINNE
    source_id: CharacterId = SIGEWINNE.character_id
    droplets: int = Field(default=0, strict=True, ge=0, le=20)
    bubble_active: bool = Field(default=False, strict=True)
    bubble_tier: int = Field(default=0, strict=True, ge=0, le=2)
    bubble_tick: int = Field(default=0, strict=True, ge=0, le=8)
    collected_hp_debt: float = Field(default=0.0, ge=0.0)
    a1_active: bool = Field(default=False, strict=True)
    convalescence_stacks: int = Field(default=0, strict=True, ge=0, le=30)
    c6_active: bool = Field(default=False, strict=True)
    battle_managed: bool = Field(default=False, strict=True)


class SigewinneInputs(StrictModel):
    shield_duration: float | None = Field(default=None, gt=0.0)
    is_final_bounce: bool = Field(default=False, strict=True)
    consume_droplets: bool = Field(default=True, strict=True)
    pickup_droplets: int = Field(default=0, strict=True, ge=0, le=20)
