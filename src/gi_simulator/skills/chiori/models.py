"""千织的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CHIORI, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from gi_simulator.models.base import StrictModel


class ChioriState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = CHIORI
    source_id: CharacterId = CHIORI.character_id
    skill_level: int = Field(default=10, strict=True, ge=1, le=15)
    a1_window: bool = False
    a1_triggered: bool = False
    seize_the_moment: bool = False
    seize_hits_left: int = Field(default=0, strict=True, ge=0, le=2)
    seize_ready: bool = True
    tailoring: bool = False
    c4_active: bool = False
    c4_hits_left: int = Field(default=0, strict=True, ge=0, le=3)
    c4_ready: bool = True
    c4_lockout: bool = False
    tamoto_active: bool = False
    tamoto_construct_active: bool = False
    geo_construct_present: bool = False
    battle_managed: bool = False


class ChioriInputs(StrictModel):
    """显式动作接口输入：可声明场上存在岩元素创造物或触发织锦/裁锦分支。"""
    geo_construct_present: bool | None = None
    trigger_a1_tapestry: bool = False
