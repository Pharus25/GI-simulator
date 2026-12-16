"""黑缨枪的显式输入模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class BlackTasselInputs(StrictModel):
    """显式输入：目标是否为史莱姆类敌人（按帧战斗引擎单目标模型无敌人种类，默认 False）。"""
    slime_enemy: bool = Field(default=False, strict=True)
