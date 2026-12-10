"""绝弦：元素战技与元素爆发增伤；常驻效果，只读收集。"""
from gi_simulator.models import Buff
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import SOURCE


def collect_passive_buffs(context):
    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], damage_bonus=bonus, damage_types=['skill', 'burst']), SOURCE, 'bonus',
                      owner_id=context.character.id)]


class TheStringless(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
