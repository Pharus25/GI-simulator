"""试作星镰 的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class PrototypeStarglitterState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=2)
