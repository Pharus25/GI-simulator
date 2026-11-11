"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class Scroll(EquipmentEffect):
    def on_event(self, context, request, event):
        return mechanics.resolve_set_event(context, request, event)
