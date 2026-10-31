"""Caller-owned equipment states and explicit trigger gates."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from gi_simulator.models.registered import EquipmentStates


class AzurelightState(StrictModel):
    active: bool = False


class FinaleState(StrictModel):
    normal_blocked: bool = False
    burst_blocked: bool = False


class GoldenTroupeState(StrictModel):
    recent_switch: bool = False


class SplendorState(StrictModel):
    skill_stacks: int = Field(default=0, ge=0, le=3, strict=True)
    hp_stacks: int = Field(default=0, ge=0, le=2, strict=True)


class SplendorTriggers(StrictModel):
    self_ready: bool | None = None
    teammate_ready: bool | None = None


class ThrillingTalesState(StrictModel):
    ready: bool = True


class FavoniusInputs(StrictModel):
    ready: bool | None = None
    proc: bool | None = None


class TenacityInputs(StrictModel):
    ready: bool | None = None


class EquipmentState(StrictModel):
    energy: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    effects: EquipmentStates = Field(default_factory=dict)

    def effect(self, key):
        """Explicitly initialize one registered effect slot on this state."""
        from gi_simulator.extensions.registry import equipment_registration, resolve
        registration = equipment_registration(key)
        model = resolve(registration.state_model)
        if model is None:
            raise ValueError(f'{key} has no state model')
        return self.effects.setdefault(key, model())
