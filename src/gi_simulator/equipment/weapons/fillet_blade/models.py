"""吃虎鱼刀的状态与逐段显式输入模型。"""
from gi_simulator.models.base import StrictModel


class FilletBladeState(StrictModel):
    """「决」的冷却就绪状态。"""
    icd_ready: bool = True
    # 按帧战斗预先抽好的、下一次反应伤害（无逐段输入）的 50% 判定结果；用掉后由 battle.py 重抽。
    # None 表示不在按帧战斗中，此时反应伤害改读显式输入。
    reaction_roll: bool | None = None


class FilletBladeInputs(StrictModel):
    """逐段输入：50% 概率判定结果（``proc``）。"""
    proc: bool | None = None
