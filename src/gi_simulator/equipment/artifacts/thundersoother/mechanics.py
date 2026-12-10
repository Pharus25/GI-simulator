"""平息鸣雷的尊者：命中时按敌人雷元素附着状态提高伤害；二件套角色雷元素抗性未模拟（与 gcsim 一致）。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, ELECTRO_DAMAGE_BONUS


def hit_damage_bonus(context, request, skill, hit_context):
    owner = context.character.id
    auras = hit_context.enemy_auras
    if auras is None:
        observe(SOURCE, 'electro_damage', owner_id=owner, reason='enemy_auras_not_provided')
        return []
    if 'electro' not in auras:
        observe(SOURCE, 'electro_damage', owner_id=owner, reason='enemy_not_affected_by_electro')
        return []
    return [collected(Buff(name='平息鸣雷的尊者·雷元素影响', damage_bonus=ELECTRO_DAMAGE_BONUS),
                      SOURCE, 'electro_damage', owner_id=owner)]


class Thundersoother(EquipmentEffect):
    """二件套雷抗未模拟；四件套在命中时按敌人雷元素状态增伤。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
