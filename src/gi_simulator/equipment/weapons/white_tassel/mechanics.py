"""白缨枪：普通攻击伤害提升（实时读取）。"""
from gi_simulator.models import Buff
from ...explanation import collected
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (dmg_bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            damage_bonus=dmg_bonus,
            damage_types=['normal'],
        ),
        SOURCE, 'damage_bonus', owner_id=context.character.id,
    )]


class WhiteTassel(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
