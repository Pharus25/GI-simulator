"""Equipment stage orchestration; business rules live in mechanics."""
from ...types import EquipmentEffect
from . import mechanics


class FinaleOfDeepGalleries(EquipmentEffect):
    def collect_buffs(self, context):
        return mechanics.collect_passive_buffs(context)

    def after_damage(self, context, skill, result):
        return mechanics.block_opposite_damage_bonus(context, skill, result)
