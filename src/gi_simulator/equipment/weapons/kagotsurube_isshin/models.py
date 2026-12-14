"""笼钓瓶一心的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class KagotsurubeIsshinState(StrictModel):
    """是否处于攻击力提升窗口（``active``）与是否已过限频（``ready``）。"""
    active: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
