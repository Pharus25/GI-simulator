"""「究极霸王超级魔剑」：常驻攻击力提升（含美露莘声援加成）。"""
from gi_simulator.models import Buff
from ...explanation import collected
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import DEFAULT_MELUSINES, MELUSINES_CAP, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (base_atk_percent, melusine_max_atk_percent) = resolve_weapon_properties(context.weapon)
    additional = melusine_max_atk_percent * (DEFAULT_MELUSINES / MELUSINES_CAP)
    return [
        collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=base_atk_percent + additional),
            SOURCE,
            'attack',
            owner_id=context.character.id,
        )
    ]


class UltimateOverlordsMegaMagicSword(EquipmentEffect):
    """常驻攻击力提升（StatMod）。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
