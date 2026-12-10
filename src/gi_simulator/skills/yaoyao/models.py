"""瑶瑶的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, YAOYAO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class YaoyaoState(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = YAOYAO
    source_id: CharacterId = YAOYAO.character_id
    adeptal_legacy_active: bool = False
    throwing_count: int = Field(default=0, strict=True, ge=0, le=2)
    jumping_count: int = Field(default=0, strict=True, ge=0, le=3)
    c2_ready: bool = True
    battle_managed: bool = False


class YaoyaoInputs(StrictModel):
    """``radish_hits_party``：白玉萝卜炸裂范围是否覆盖场上角色（决定治疗、一命与突破四），默认覆盖；
    按帧战斗按 gcsim 的投掷目标与默认站位给出。"""
    c2_ready: bool | None = None
    radish_hits_party: bool = True
