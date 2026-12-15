"""圣祭者的辉杖的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class SacrificersStaffState(StrictModel):
    stacks: int = Field(default=0, strict=True, ge=0, le=3)
