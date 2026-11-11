"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class Splendor(EquipmentEffect):
    def collect_buffs(self, context):
        return mechanics.collect_passive_buffs(context)

    def on_health_events(self, context, request, events):
        return mechanics.stack_health_change_bonuses(context, request, events)
