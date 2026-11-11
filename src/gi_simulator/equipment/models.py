"""Generic equipment state container; item models live beside their mechanisms."""
from pydantic import Field
from gi_simulator.models.base import StrictModel
from gi_simulator.models.registered import EquipmentStates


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
