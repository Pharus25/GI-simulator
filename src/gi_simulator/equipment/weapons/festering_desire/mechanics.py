"""腐殖之剑：元素战技增伤与暴击率；常驻，只读查询。"""
from gi_simulator.models import Buff
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import PASSIVE_NAME, SOURCE


def skill_buffs(context):
    meta, _, _, (bonus, crit) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            damage_bonus=bonus,
            crit_rate=crit,
            damage_types=['skill'],
        ),
        SOURCE, 'skill', owner_id=context.character.id,
    )]


class FesteringDesire(EquipmentEffect):
    def collect_buffs(self, context):
        return skill_buffs(context)
