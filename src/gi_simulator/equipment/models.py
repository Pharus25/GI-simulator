"""Caller-owned equipment states and explicit trigger gates."""
from typing import ClassVar
from pydantic import Field, model_validator
from gi_simulator.models.base import StrictModel


class AzurelightState(StrictModel):
    equipment_key: ClassVar[str] = 'azurelight'
    active: bool = False


class FinaleState(StrictModel):
    equipment_key: ClassVar[str] = 'finale'
    normal_blocked: bool = False
    burst_blocked: bool = False


class GoldenTroupeState(StrictModel):
    equipment_key: ClassVar[str] = 'golden_troupe'
    recent_switch: bool = False


class SplendorState(StrictModel):
    skill_stacks: int = Field(default=0, ge=0, le=3, strict=True)
    hp_stacks: int = Field(default=0, ge=0, le=2, strict=True)


class SplendorTriggers(StrictModel):
    self_ready: bool | None = None
    teammate_ready: bool | None = None


class ThrillingTalesState(StrictModel):
    equipment_key: ClassVar[str] = 'thrilling_tales'
    ready: bool = True


class EquipmentState(StrictModel):
    thrilling_tales: ThrillingTalesState = Field(default_factory=ThrillingTalesState)
    splendor: SplendorState = Field(default_factory=SplendorState)
    energy: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    azurelight: AzurelightState = Field(default_factory=AzurelightState)
    finale: FinaleState = Field(default_factory=FinaleState)
    golden_troupe: GoldenTroupeState = Field(default_factory=GoldenTroupeState)

    @model_validator(mode='before')
    @classmethod
    def migrate_legacy_flags(cls, value):
        if not isinstance(value, dict):
            return value
        value = dict(value)
        for old, group, field in (
            ('azurelight_active', 'azurelight', 'active'),
            ('finale_normal_blocked', 'finale', 'normal_blocked'),
            ('finale_burst_blocked', 'finale', 'burst_blocked'),
        ):
            if old not in value:
                continue
            nested = value.get(group, {})
            nested = nested.model_dump() if isinstance(nested, StrictModel) else dict(nested)
            flag = value.pop(old)
            if field in nested and nested[field] != flag:
                raise ValueError(f'Conflicting equipment state: {old} and {group}.{field}')
            value[group] = {**nested, field: flag}
        return value

    # Compatibility for callers of the initial Skirk implementation.
    @property
    def azurelight_active(self):
        return self.azurelight.active

    @azurelight_active.setter
    def azurelight_active(self, value):
        self.azurelight.active = value

    @property
    def finale_normal_blocked(self):
        return self.finale.normal_blocked

    @finale_normal_blocked.setter
    def finale_normal_blocked(self, value):
        self.finale.normal_blocked = value

    @property
    def finale_burst_blocked(self):
        return self.finale.burst_blocked

    @finale_burst_blocked.setter
    def finale_burst_blocked(self, value):
        self.finale.burst_blocked = value
