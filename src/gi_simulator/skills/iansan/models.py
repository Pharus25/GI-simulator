"""伊安珊的持久状态。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, IANSAN
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class IansanState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = IANSAN
    source_id: CharacterId = IANSAN.character_id

    blessing: bool = Field(default=False, strict=True)
    nightsoul: float = Field(default=0.0, ge=0.0, le=54.0, allow_inf_nan=False)
    fast_skill: bool = Field(default=False, strict=True)
    burst_active: bool = Field(default=False, strict=True)
    burst_atk_bonus: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)

    a1_active: bool = Field(default=False, strict=True)
    a1_icd: bool = Field(default=False, strict=True)
    a1_increase: bool = Field(default=False, strict=True)

    a4_active: bool = Field(default=False, strict=True)
    a4_icd: bool = Field(default=False, strict=True)

    c1_points: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
    c1_icd: bool = Field(default=False, strict=True)

    c4_generated: bool = Field(default=False, strict=True)
    c4_stacks: int = Field(default=0, strict=True, ge=0, le=2)
    points_overflow: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)

    c6_active: bool = Field(default=False, strict=True)
    c6_target_id: int | None = Field(default=None, strict=True)

    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    battle_managed: bool = Field(default=False, strict=True)
