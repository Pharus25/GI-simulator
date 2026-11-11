"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class Tenacity(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return mechanics.trigger_skill_hit(context, request, skill, result, hit_context)
