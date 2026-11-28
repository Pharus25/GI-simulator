"""兹白的持久状态；无时钟，模式与窗口到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, ZIBAI
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class ZibaiState(OwnedCharacterState):
    """兹白状态。

    ``phase_shift``：处于「月转时隙」模式；``radiance``：「时隙浮光」（0~100，离开模式后保留，gcsim 同）；
    ``strides``：本次模式已施放的灵驹飞踏次数。``descent``：突破一「太阴降」。``c1_pending``：一命，本次模式首次
    灵驹飞踏的第二段尚未获得增伤。``splendor``：四命「月涣华」。``c6_elevation``：六命擢升（百分点，0 为无）。
    ``keep_combo``：四命且处于模式中，普攻段数不会重置（按帧战斗读取）。
    """
    owner: ClassVar[CharacterIdentity] = ZIBAI
    source_id: CharacterId = ZIBAI.character_id
    phase_shift: bool = Field(default=False, strict=True)
    radiance: float = Field(default=0, ge=0, le=100, allow_inf_nan=False)
    strides: int = Field(default=0, ge=0, le=5, strict=True)
    descent: bool = Field(default=False, strict=True)
    c1_pending: bool = Field(default=False, strict=True)
    splendor: bool = Field(default=False, strict=True)
    c6_elevation: float = Field(default=0, ge=0, allow_inf_nan=False)
    keep_combo: bool = Field(default=False, strict=True)
