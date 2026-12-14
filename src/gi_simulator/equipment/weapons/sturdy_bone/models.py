"""弥坚骨的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_STACKS


class SturdyBoneState(StrictModel):
    """剩余可附加普通攻击基础伤害的次数（0 表示未激活或已耗尽/到期）。"""
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_STACKS)
