"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class SymphonistOfScents(EquipmentEffect):
    def collect_buffs(self, context):
        return mechanics.collect_passive_buffs(context)

    def after_healing(self, context, request, healings):
        return mechanics.grant_healing_echo(context, request, healings)
