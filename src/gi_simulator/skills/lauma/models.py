"""菈乌玛的持久状态与显式输入；无时钟，到期由调用方或按帧适配器推进。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, LAUMA
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState
from .definition import MAX_DEW, SANCTUARY_TICKS

MAX_HYMNS = 99


class LaumaState(OwnedCharacterState):
    """菈乌玛状态。

    ``sanctuary`` / ``skill_level``：霜林圣域存在，以及施放战技时的最终等级（圣域攻击按它计算）。
    ``moon_song``：月咏层数。``burst_window`` / ``burst_level``：爆发后十五秒内与施放时的爆发最终等级；
    ``song_converted`` 表示本次爆发已把月咏转化为苍色祷歌。
    ``hymn_burst`` / ``hymn_song`` / ``hymn_c6``：三类来源的苍色祷歌层数，各自独立计时（消耗顺序：六命 → 月咏 → 爆发）。
    ``skip_hymn``：下一次月绽放伤害不消耗苍色祷歌（六命圣域月绽放）。``c6_strikes``：本次圣域已追加的六命月绽放次数。
    ``a1_active`` / ``c1_active``：突破一、一命窗口。``c4_ready``：四命回能限频。
    """
    owner: ClassVar[CharacterIdentity] = LAUMA
    source_id: CharacterId = LAUMA.character_id
    sanctuary: bool = Field(default=False, strict=True)
    skill_level: int = Field(default=10, ge=1, le=15, strict=True)
    moon_song: int = Field(default=0, ge=0, le=MAX_DEW, strict=True)
    burst_window: bool = Field(default=False, strict=True)
    burst_level: int = Field(default=10, ge=1, le=15, strict=True)
    song_converted: bool = Field(default=False, strict=True)
    hymn_burst: int = Field(default=0, ge=0, le=MAX_HYMNS, strict=True)
    hymn_song: int = Field(default=0, ge=0, le=MAX_HYMNS, strict=True)
    hymn_c6: int = Field(default=0, ge=0, le=MAX_HYMNS, strict=True)
    skip_hymn: bool = Field(default=False, strict=True)
    c6_strikes: int = Field(default=0, ge=0, le=SANCTUARY_TICKS, strict=True)
    a1_active: bool = Field(default=False, strict=True)
    c1_active: bool = Field(default=False, strict=True)
    c4_ready: bool = Field(default=True, strict=True)

    @property
    def hymns(self) -> int:
        return self.hymn_burst + self.hymn_song + self.hymn_c6


class LaumaInputs(StrictModel):
    """长按元素战技消耗的草露数（1~3）。按帧战斗从元素系统读取并消耗，显式接口由调用方提供。"""
    dew: int = Field(ge=1, le=MAX_DEW, strict=True)
