"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class ThrillingTales(EquipmentEffect):
    def on_transition(self, context, request, next_active_index):
        return mechanics.grant_switch_attack(context, request, next_active_index)
