"""凝光 的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, NINGGUANG
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class NingguangState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = NINGGUANG
    source_id: CharacterId = NINGGUANG.character_id
    star_jades: int = Field(default=0, strict=True, ge=0, le=7)
    screen_active: bool = False
    c2_ready: bool = True
    prev_attack: Literal["left", "right", "twirl"] = "left"
    battle_managed: bool = False


class NingguangInputs(StrictModel):
    noscreen: int | None = Field(default=None, strict=True, ge=0, le=1)
    jade: int | None = Field(default=None, strict=True, ge=0, le=6)
    screen: int | None = Field(default=None, strict=True, ge=0, le=6)
    travel: int | None = Field(default=None, strict=True, ge=0)
    trigger_a4: bool | None = None
