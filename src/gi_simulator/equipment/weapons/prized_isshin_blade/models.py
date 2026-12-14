"""「一心传」名刀的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class PrizedIsshinBladeState(StrictModel):
    """是否已过 8 秒限频（``ready``）。"""
    ready: bool = Field(default=True, strict=True)
