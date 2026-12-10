"""「渔获」：元素爆发增伤与暴击率；常驻，只读查询。"""
from gi_simulator.models import Buff
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import SOURCE


def burst_buffs(context):
    meta, _, _, (bonus, crit) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=f'{meta["name"]}·元素爆发', damage_bonus=bonus, crit_rate=crit, damage_types=['burst']),
                      SOURCE, 'burst', owner_id=context.character.id)]


class TheCatch(EquipmentEffect):
    def collect_buffs(self, context):
        return burst_buffs(context)
