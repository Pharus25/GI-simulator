"""Caller-owned combat snapshots. Durations are metadata, never an implicit clock."""
from typing import ClassVar, Literal
from pydantic import Field, model_validator
from .base import StrictModel
from .furina import SplendorState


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


class EquipmentState(StrictModel):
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


class SkirkState(StrictModel):
    source_id: Literal[10000114] = 10000114
    stance: Literal['normal', 'flash', 'hold'] = 'normal'
    subtlety: float = Field(default=0, ge=0, le=100, allow_inf_nan=False)
    void_rifts: int = Field(default=0, strict=True, ge=0, le=3)
    crossing_sources: list[int] = Field(default_factory=list, max_length=3)
    wither_remaining: int = Field(default=0, strict=True, ge=0, le=10)
    wither_rifts: int = Field(default=0, strict=True, ge=0, le=3)
    wither_level: int = Field(default=10, strict=True, ge=1, le=15)
    c2_active: bool = False
    c6_stacks: int = Field(default=0, strict=True, ge=0, le=3)

    @model_validator(mode='after')
    def check_sources(self):
        if len(set(self.crossing_sources)) != len(self.crossing_sources):
            raise ValueError('Death crossing sources must be unique')
        if self.source_id in self.crossing_sources:
            raise ValueError('Skirk cannot grant herself Death crossing')
        if self.stance != 'flash' and (self.wither_remaining or self.c2_active):
            raise ValueError('Wither and C2 attack window require flash stance')
        return self


class HitContext(StrictModel):
    """Explicit confirmation of hit and timing gates, one entry per damage component."""
    hit: bool = True
    wither_ready: bool | None = None
    c6_ready: bool | None = None


class StateEvent(StrictModel):
    source_id: int
    key: str
    operation: Literal['activate', 'refresh', 'consume', 'clear']
    duration: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    amount: float | None = None
    target_id: int | None = None
