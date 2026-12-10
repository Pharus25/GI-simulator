"""七七的动态状态与单次命中输入。"""
from typing import Literal
from pydantic import Field
from gi_simulator.models.base import StrictModel


class QiqiState(StrictModel):
    """七七的战斗状态。

    ``herald_active``：仙法·寒病鬼差激活中（15 秒）。
    ``talisman_active``：目标处于「度厄真符」标记中（爆发 15 秒 / 突破四 6 秒）。

    以下只用于启示版（``PartyMember.revelation``）：``radiance``：七七当前的辉映状态，显式接口由调用方设置，按帧战斗从
    元素系统同步；``c6_stacks``：六命「起死回骸·启示」剩余层数（施放爆发后 12 秒内有效，到期清零）。
    """
    herald_active: bool = False
    talisman_active: bool = False
    radiance: Literal['none', 'stellar_conduct', 'stellar_swirl'] = 'none'
    c6_stacks: int = Field(default=0, ge=0, le=4, strict=True)


class QiqiHitInputs(StrictModel):
    """七七的命中级输入。

    ``a4_trigger``：显式接口中由调用方指定突破四「玉签偶开」（50% 几率施加 6 秒度厄真符）是否触发；
    按帧战斗中由适配器按冷却与概率抽样。
    ``battle_managed_heals``：按帧战斗中由适配器按锁面板快照结算寒病鬼差普攻/重击治疗，跳过单步默认实时治疗。
    """
    a4_trigger: bool | None = None
    battle_managed_heals: bool = False


class QiqiInputs(StrictModel):
    """七七的动作级输入（启示版）。

    ``burst_stellar``：本次元素爆发是否追加星超导伤害；``None`` 时按 ``QiqiState.radiance`` 是否为辉映·星超导判断。
    按帧战斗中由适配器按施放当帧（gcsim 在施放时判定）的辉映状态填写，因为爆发效果在第 40 帧才结算。
    """
    burst_stellar: bool | None = None
