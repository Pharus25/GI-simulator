"""天光的纺琴状态模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class EtherlightSpindleLuteState(StrictModel):
    active: bool = Field(default=False, strict=True)
