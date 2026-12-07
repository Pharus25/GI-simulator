"""灾悔 的装备状态与显式输入。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class DisasterAndRemorseState(StrictModel):
    """纷争之途、无赦、无愈与各冷却窗口状态。"""
    path_of_conflict: bool = Field(default=False, strict=True)
    unforgivable: bool = Field(default=False, strict=True)
    irreparable: bool = Field(default=False, strict=True)
    rite: bool = Field(default=False, strict=True)
    ready: bool = Field(default=True, strict=True)
    na_ca_ready: bool = Field(default=True, strict=True)
    skill_burst_ready: bool = Field(default=True, strict=True)
