"""群王局戏状态模型。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ClashOfKingsState(StrictModel):
    buff_active: bool = Field(default=False, strict=True)
    ext_active: bool = Field(default=False, strict=True)
    icd_ready: bool = Field(default=True, strict=True)
