"""弹弓的逐段输入模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SlingshotInputs(StrictModel):
    """箭矢飞行帧数（命中帧 − 发射锁面板帧）；未提供时回退到组件飞行时间表。"""
    travel_frames: int | None = Field(default=None, ge=0)
