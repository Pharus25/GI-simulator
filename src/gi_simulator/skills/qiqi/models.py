"""七七的动态状态与单次命中输入。"""
from gi_simulator.models.base import StrictModel


class QiqiState(StrictModel):
    """七七的战斗状态。

    ``herald_active``：仙法·寒病鬼差激活中（15 秒）。
    ``talisman_active``：目标处于「度厄真符」标记中（爆发 15 秒 / 突破四 6 秒）。
    """
    herald_active: bool = False
    talisman_active: bool = False


class QiqiHitInputs(StrictModel):
    """七七的命中级输入。

    ``a4_trigger``：显式接口中由调用方指定突破四「玉签偶开」（50% 几率施加 6 秒度厄真符）是否触发；
    按帧战斗中由适配器按冷却与概率抽样。
    ``battle_managed_heals``：按帧战斗中由适配器按锁面板快照结算寒病鬼差普攻/重击治疗，跳过单步默认实时治疗。
    """
    a4_trigger: bool | None = None
    battle_managed_heals: bool = False
