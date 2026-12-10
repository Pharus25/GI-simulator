"""赛诺的持久状态与显式输入。"""
from typing import ClassVar, Literal
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, CYNO
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.base import StrictModel
from gi_simulator.models.character_state import OwnedCharacterState


class CynoState(OwnedCharacterState):
    """赛诺的战斗持久状态。

    - ``pactsworn``：是否处于「启途誓使」状态（元素爆发或启示版战技开启，退场或到期解除）。
    - ``burst_extensions``：本次启途誓使期间已通过「冥祭」延长的次数（至多 2 次；启示版战技进入时设为 2，不可延长）。
    - ``burst_level``：最近一次进入爆发时的最终等级，用于启途誓使普攻/重击/下落伤害。
    - ``endseer`` / ``endseer_extended``：突破天赋一「末途真眼」是否激活，以及本次真眼是否已通过冲刺延长一次。
    - ``c1_active``：一命普攻攻速 +20% 是否激活。
    - ``together_we_rise`` / ``together_we_rise_holder``：启示版一命「并肩而起」是否激活及其当前持有队员索引。
    - ``c2_stacks`` / ``c2_ready``：二命雷元素伤害加成层数（0～5）及 0.1 秒冷却门控。
    - ``c2_rev_stacks`` / ``c2_rev_ready``：启示版二命直接星超导增伤层数（0～5）及 0.1 秒冷却门控。
    - ``c4_count`` / ``c4_rev_ready``：四命单次爆发内触发次数（0～5）及启示版四命 18 秒冷却门控。
    - ``c6_stacks`` / ``c6_ready``：六命「豺祭」层数（0～8）及 0.4 秒冷却门控。
    - ``radiance``：当前辉映状态（按帧战斗从元素系统同步）。
    """
    owner: ClassVar[CharacterIdentity] = CYNO
    source_id: CharacterId = CYNO.character_id
    pactsworn: bool = Field(default=False, strict=True)
    burst_extensions: int = Field(default=0, strict=True, ge=0, le=2)
    burst_level: int = Field(default=10, strict=True, ge=1, le=15)
    endseer: bool = Field(default=False, strict=True)
    endseer_extended: bool = Field(default=False, strict=True)
    c1_active: bool = Field(default=False, strict=True)
    together_we_rise: bool = Field(default=False, strict=True)
    together_we_rise_holder: int | None = Field(default=None, strict=True, ge=0, le=3)
    c2_stacks: int = Field(default=0, strict=True, ge=0, le=5)
    c2_ready: bool = Field(default=True, strict=True)
    c2_rev_stacks: int = Field(default=0, strict=True, ge=0, le=5)
    c2_rev_ready: bool = Field(default=True, strict=True)
    c4_count: int = Field(default=0, strict=True, ge=0, le=5)
    c4_rev_ready: bool = Field(default=True, strict=True)
    c6_stacks: int = Field(default=0, strict=True, ge=0, le=8)
    c6_ready: bool = Field(default=True, strict=True)
    radiance: Literal['none', 'stellar_conduct', 'stellar_swirl'] = 'none'


class CynoInputs(StrictModel):
    """``battle_duration``：按帧战斗由适配器传入 True，爆发基础持续时间使用 gcsim 的 712 帧（含动画缓冲）。"""
    battle_duration: bool = Field(default=False, strict=True)
