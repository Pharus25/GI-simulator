"""重云：持久状态与显式输入模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ChongyunState(StrictModel):
    field_active: bool = False
    field_level: int = Field(default=10, strict=True, ge=1, le=15)
    # 当前仍享有重华叠霜领域残留效果（附魔 / 突破一攻速 / 二命减冷却）的队员 ID 列表。
    infused_members: list[int] = Field(default_factory=list)
    # 四命「浮云霜天」2 秒冷却就绪标志（显式接口维护；按帧战斗由适配器门控）。
    c4_ready: bool = True
    # 按帧战斗启用时由适配器置 True：领域第 36 帧开启、残留附魔与追冰剑诀按精确帧调度。
    battle_managed: bool = False


class ChongyunInputs(StrictModel):
    """动作级显式输入：用于不模拟敌人血量时的六命条件确认。"""
    enemy_lower_hp_ratio: bool = False


class ChongyunHitInputs(StrictModel):
    """逐段命中显式输入：按帧战斗由适配器传入四命冷却状态。"""
    c4_ready: bool | None = None
