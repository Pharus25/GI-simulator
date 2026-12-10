"""渡过烈火的贤人：命中时按敌人火元素附着状态提高伤害；二件套角色火元素抗性未模拟（与 gcsim 一致）。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, PYRO_DAMAGE_BONUS


def hit_damage_bonus(context, request, skill, hit_context):
    owner = context.character.id
    auras = hit_context.enemy_auras
    if auras is None:
        observe(SOURCE, 'pyro_damage', owner_id=owner, reason='enemy_auras_not_provided')
        return []
    if 'pyro' not in auras:
        observe(SOURCE, 'pyro_damage', owner_id=owner, reason='enemy_not_affected_by_pyro')
        return []
    return [collected(Buff(name='渡过烈火的贤人·火元素影响', damage_bonus=PYRO_DAMAGE_BONUS),
                      SOURCE, 'pyro_damage', owner_id=owner)]


class Lavawalker(EquipmentEffect):
    """二件套火抗未模拟；四件套在命中时按敌人火元素状态增伤。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
