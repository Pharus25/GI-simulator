"""白湖冬羽的持久状态模型；不含时钟。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class WhitelakeFrostfeatherState(StrictModel):
    """``slots``：3 层「湖色的哀告」（True 表示该层生效，各自独立计时）；
    ``next_slot``：下一层使用的槽位（满层时替换最早获得的一层）；
    ``stack_ready``：叠层 0.1 秒冷却是否就绪；``energy_ready``：回能 3.5 秒冷却是否就绪。"""
    slots: list[bool] = Field(default_factory=lambda: [False] * 3, min_length=3, max_length=3)
    next_slot: int = Field(default=0, ge=0, le=2, strict=True)
    stack_ready: bool = Field(default=True, strict=True)
    energy_ready: bool = Field(default=True, strict=True)
