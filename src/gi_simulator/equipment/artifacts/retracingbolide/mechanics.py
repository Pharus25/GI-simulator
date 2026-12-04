"""逆飞的流星：处于护盾庇护下时普通攻击和重击增伤；二件套护盾强效由 ARTIFACT_RULES 收集。

gcsim 在伤害结算时检查 ``CharacterIsShielded(装备者, 场上角色)``；护盾只保护当前场上角色，因此等价于装备者在场且
``ActionRequest.shielded``（按帧战斗由护盾系统逐次命中同步）。
"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, SHIELDED_BONUS

DAMAGE_TYPES = ('normal', 'charged')


def hit_damage_bonus(context, request, skill, hit_context):
    owner = context.character.id
    if skill.damage_type not in DAMAGE_TYPES:
        return []
    if not (request.shielded and request.party[request.active_index].character.id == owner):
        observe(SOURCE, 'shielded_bonus', owner_id=owner, reason='holder_not_shielded')
        return []
    return [collected(Buff(name='逆飞的流星·护盾庇护', damage_bonus=SHIELDED_BONUS, damage_types=list(DAMAGE_TYPES)),
                      SOURCE, 'shielded_bonus', owner_id=owner)]


class Retracingbolide(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_damage_bonus(context, request, skill, hit_context)
