"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class GoldenTroupe(EquipmentEffect):
    def collect_buffs(self, context):
        return mechanics.collect_passive_buffs(context)

    def on_switch(self, context, *, entering):
        return mechanics.update_switch_window(context, entering=entering)
