"""裁叶萃光的装备状态；无时钟。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import USES


class FoliarIncisionState(StrictModel):
    """``uses``：「裁叶」剩余生效次数（0 表示未持有）；``ready``：可以再次获得「裁叶」。"""
    uses: int = Field(default=0, strict=True, ge=0, le=USES)
    ready: bool = Field(default=True, strict=True)
