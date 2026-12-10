"""角斗士的终幕礼：近战武器装备者的四件套普攻增伤；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import SOURCE, KEY, NORMAL_BONUS, MELEE_WEAPONS


def collect_passive_buffs(context):
    character = context.character
    if context.artifacts is None or context.artifacts.sets.get(KEY, 0) < 4:
        return []
    if read_character_weapon_type(character.id, name=character.name) not in MELEE_WEAPONS:
        return []
    return [collected(Buff(name='角斗士的终幕礼·普攻增伤', damage_bonus=NORMAL_BONUS, damage_types=['normal']),
                      SOURCE, 'normal_bonus', owner_id=character.id)]


class GladiatorsFinale(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集；四件套按装备者武器类型判断。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)
