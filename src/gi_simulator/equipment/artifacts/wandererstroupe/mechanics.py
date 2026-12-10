"""流浪大地的乐团：法器 / 弓角色的重击增伤；二件套精通由 ARTIFACT_RULES 收集。"""
from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, CHARGED_BONUS, WEAPON_TYPES


def collect_passive_buffs(context):
    owner = context.character.id
    if read_character_weapon_type(owner) not in WEAPON_TYPES:
        observe(SOURCE, 'charged_bonus', owner_id=owner, reason='not_catalyst_or_bow')
        return []
    return [collected(Buff(name='流浪大地的乐团·重击', damage_bonus=CHARGED_BONUS, damage_types=['charged']),
                      SOURCE, 'charged_bonus', owner_id=owner)]


class Wandererstroupe(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
