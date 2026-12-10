"""Explicit health snapshots, changes, and settlement events."""

from typing import Literal
from pydantic import Field, model_validator
from .base import StrictModel
from gi_simulator.catalog.references import CharacterId


BOND_CAP_RATIO = 2  # 生命之契至多为生命值上限的 200%（gcsim）


class HealthState(StrictModel):
    """``bond`` 为生命之契（绝对数值）：受到治疗时先抵消生命之契，剩余部分才恢复生命值。"""
    current: float = Field(ge=0, allow_inf_nan=False)
    maximum: float = Field(gt=0, allow_inf_nan=False)
    bond: float = Field(default=0, ge=0, allow_inf_nan=False)

    @model_validator(mode="after")
    def bounds(self):
        if self.current > self.maximum:
            raise ValueError("Current health exceeds maximum")
        if self.bond > self.maximum * BOND_CAP_RATIO * (1 + 1e-9):
            raise ValueError("Bond of Life exceeds 200% of max HP")
        return self

    @property
    def bond_ratio(self):
        return self.bond / self.maximum


class HealthChange(StrictModel):
    target_id: CharacterId
    amount: float = Field(allow_inf_nan=False)
    reason: Literal["damage", "drain", "healing", "bond"]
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
    # 生命之契在本次结算前后的数值；``bond`` 变化的 ``amount`` 为增减量（正为赋予）。
    bond_before: float = 0
    bond_after: float = 0
