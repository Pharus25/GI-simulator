"""Explicit health snapshots and Furina trigger state; no clock."""

from typing import Literal
from pydantic import Field, model_validator
from .base import StrictModel


class HealthState(StrictModel):
    current: float = Field(ge=0, allow_inf_nan=False)
    maximum: float = Field(gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def bounds(self):
        if self.current > self.maximum:
            raise ValueError("Current health exceeds maximum")
        return self


class HealthChange(StrictModel):
    target_id: int
    amount: float = Field(allow_inf_nan=False)
    reason: Literal["damage", "drain", "healing"]
    source_id: int


class HealthEvent(StrictModel):
    target_id: int
    source_id: int
    reason: str
    before: float
    after: float
    maximum: float
    theoretical: float
    effective: float
    overflow: float = 0


class FurinaState(StrictModel):
    source_id: Literal[10000089] = 10000089
    alignment: Literal["ousia", "pneuma"] = "ousia"
    salon_active: bool = False
    skill_level: int = Field(default=10, ge=1, le=15)
    burst_active: bool = False
    burst_level: int = Field(default=10, ge=1, le=15)
    fanfare: float = Field(default=0, ge=0, le=400, allow_inf_nan=False)
    overflow: float = Field(default=0, ge=0, le=400, allow_inf_nan=False)
    c6_remaining: int = Field(default=0, ge=0, le=6, strict=True)
    c6_healing_duration: float = Field(default=0, ge=0, allow_inf_nan=False)
    passive_healing_active: bool = False


class FurinaTriggers(StrictModel):
    arkhe_ready: bool | None = None
    c4_ready: bool | None = None
    c6_ready: bool | None = None


class SplendorState(StrictModel):
    skill_stacks: int = Field(default=0, ge=0, le=3, strict=True)
    hp_stacks: int = Field(default=0, ge=0, le=2, strict=True)


class SplendorTriggers(StrictModel):
    self_ready: bool | None = None
    teammate_ready: bool | None = None
