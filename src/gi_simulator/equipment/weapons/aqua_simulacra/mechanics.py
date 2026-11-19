"""若水：常驻生命值与增伤。单目标模拟中敌人始终在周围（gcsim 每 30 帧检查 8 米内敌人）。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE


def collect_passive_buffs(context):
    meta, _, _, (hp_percent, damage_bonus) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    return [collected(Buff(name=f'{meta["name"]}·生命值', hp_percent=hp_percent), SOURCE, 'hp', owner_id=owner),
            collected(Buff(name=f'{meta["name"]}·增伤', damage_bonus=damage_bonus), SOURCE, 'damage', owner_id=owner)]


class AquaSimulacra(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
