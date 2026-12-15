"""勘探钻机的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from .definition import MAX_SYMBOLS


class ProspectorsDrillState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=MAX_SYMBOLS)
    ready: bool = True
