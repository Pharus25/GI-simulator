"""真语秘匣的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class ReliquaryOfTruthState(StrictModel):
    secret_active: bool = Field(default=False, strict=True)
    moon_active: bool = Field(default=False, strict=True)
