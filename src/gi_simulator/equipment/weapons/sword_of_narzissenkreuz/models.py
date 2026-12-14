"""水仙十字之剑的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SwordOfNarzissenkreuzState(StrictModel):
    """是否已过 12 秒限频（``ready``）。"""
    ready: bool = Field(default=True, strict=True)
