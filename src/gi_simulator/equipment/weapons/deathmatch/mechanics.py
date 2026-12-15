"""决斗之枪：单目标模型下常驻适用少于 2 个敌人的攻击力加成。"""
from gi_simulator.models import Buff
from ...explanation import collected
from ...types import EquipmentEffect
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (_, _, single_attack_percent) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=single_attack_percent),
        SOURCE,
        'single_target',
        owner_id=context.character.id,
    )]


class Deathmatch(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
