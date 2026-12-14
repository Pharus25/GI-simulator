"""熔猎异端之刃的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class HereticsMoltenBladeState(StrictModel):
    """``active``：「映落瞳中的初光」是否生效；``ready``：14 秒限频是否就绪；``distance``：上一秒移动距离（米）。"""
    active: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
    distance: float = Field(default=0.0, ge=0.0, allow_inf_nan=False)
