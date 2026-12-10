"""尘光七谕的装备状态。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class AngelosHeptadesState(StrictModel):
    light_active: bool = Field(default=False, strict=True)
    energy_ready: bool = Field(default=True, strict=True)
    cached_bonus: float = Field(default=0.0, ge=0.0)
