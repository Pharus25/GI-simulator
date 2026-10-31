"""Explicit health snapshots, changes, and settlement events."""

from typing import Literal
from pydantic import Field, model_validator
from .base import StrictModel
from gi_simulator.catalog.references import CharacterId


class HealthState(StrictModel):
    current: float = Field(ge=0, allow_inf_nan=False)
    maximum: float = Field(gt=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def bounds(self):
        if self.current > self.maximum:
            raise ValueError("Current health exceeds maximum")
        return self


class HealthChange(StrictModel):
    target_id: CharacterId
    amount: float = Field(allow_inf_nan=False)
    reason: Literal["damage", "drain", "healing"]
    source_id: CharacterId


class HealthEvent(StrictModel):
    target_id: CharacterId
    source_id: CharacterId
    reason: str
    before: float
    after: float
    maximum: float
    theoretical: float
    effective: float
    overflow: float = 0
