"""诺艾尔的持久状态与逐段输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, NOELLE
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class NoelleState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = NOELLE
    source_id: CharacterId = NOELLE.character_id

    shield_active: bool = False
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    burst_active: bool = False
    burst_flat_attack: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
    a4_hits: int = Field(default=0, strict=True, ge=0, le=3)
    a1_icd_active: bool = False
    ca_spinning: bool = False


class NoelleHitInputs(StrictModel):
    """诺艾尔逐段命中输入：显式接口或战斗 RNG 填入护心铠治疗是否触发。"""
    heal_triggered: bool | None = None
