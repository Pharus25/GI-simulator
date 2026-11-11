"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class FavoniusSword(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return mechanics.trigger_critical_particles(context, request, skill, result, hit_context)
