"""寸心余响状态模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class EchoesOfTheHeartState(StrictModel):
    em_active: bool = Field(default=False, strict=True)
    stellar_active: bool = Field(default=False, strict=True)
