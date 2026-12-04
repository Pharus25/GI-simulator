"""林尼的持久状态模型。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LYNEY
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class GrinMalkinHatState(StrictModel):
    hat_id: int = Field(strict=True, ge=1)
    hp_drained: bool = False
    talent_level: int = Field(default=10, strict=True, ge=1, le=15)


class LyneyState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = LYNEY
    source_id: CharacterId = LYNEY.character_id

    prop_surplus_stacks: int = Field(default=0, strict=True, ge=0, le=5)
    last_skill_stacks: int = Field(default=0, strict=True, ge=0, le=5)
    c2_stacks: int = Field(default=0, strict=True, ge=0, le=3)
    burst_active: bool = False
    hats: list[GrinMalkinHatState] = Field(default_factory=list)
    next_hat_id: int = Field(default=1, strict=True, ge=1)
    c1_ready: bool = True
    thorn_ready: bool = True
    battle_managed: bool = False
