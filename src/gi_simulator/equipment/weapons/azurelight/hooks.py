"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class Azurelight(EquipmentEffect):
    def collect_buffs(self, context):
        return mechanics.collect_passive_buffs(context)

    def on_cast(self, context, request):
        return mechanics.activate_skill_window(context, request)
