"""提纳里的持续战斗状态模型。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import TIGHNARI, CharacterIdentity
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import SUFFUSION_ARROWS


class TighnariState(OwnedCharacterState):
    """提纳里的持续状态：通塞识剩余箭数、突破一精通窗口、二命领域草伤窗口。"""
    owner: ClassVar[CharacterIdentity] = TIGHNARI
    source_id: CharacterId = TIGHNARI.character_id
    wreath_arrows: int = Field(default=0, strict=True, ge=0, le=SUFFUSION_ARROWS)
    a1: bool = False
    c2: bool = False
    # 按帧战斗由适配器精确调度突破一（放箭 +1 帧）与二命（领域生成时生效、810 帧到期）。
    battle_managed: bool = False

    @property
    def vijnanasuffusion(self) -> bool:
        return self.wreath_arrows > 0
