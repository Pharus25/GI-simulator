"""竭泽的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class EndOfTheLineState(StrictModel):
    active: bool = False
    effect_icd_ready: bool = True
    dmg_icd_ready: bool = True
    proc_count: int = Field(default=0, strict=True, ge=0, le=3)
