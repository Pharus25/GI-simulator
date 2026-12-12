"""早柚的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, SAYU
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState

AbsorbElement = Literal['pyro', 'hydro', 'electro', 'cryo']


class SayuState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = SAYU
    source_id: CharacterId = SAYU.character_id
    skill_active: bool = False
    skill_end_frame: int = -1
    absorbed: AbsorbElement | None = None
    c2_stacks: int = Field(default=0, strict=True, ge=0, le=20)
    daruma_active: bool = False
    daruma_level: int = Field(default=10, strict=True, ge=1, le=15)
    a1_ready: bool = True
    c4_ready: bool = True
    battle_managed: bool = False


class SayuInputs(StrictModel):
    """显式动作接口下的可选输入：指定长按战技发生元素转化的元素。"""
    absorbed: AbsorbElement | None = None
