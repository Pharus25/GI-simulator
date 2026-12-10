"""碧落之珑的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class JadefallsSplendorState(StrictModel):
    """``active`` 为「定土玉圭」是否处于激活状态。"""
    active: bool = Field(default=False, strict=True)
