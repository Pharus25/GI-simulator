"""绝缘之旗印：元素爆发命中时按当前元素充能效率提高伤害；二件套由 ARTIFACT_RULES 收集。

充能效率在命中时读取装备者的实时面板（gcsim 同样在每次攻击时重新计算，锁面板的爆发也不例外），不含按面板换算出的充能（gcsim ``NonExtraStat``，如西福斯的月光、旅行者（雷）的勾玉）。
"""
from gi_simulator.engine.member_stats import resolve_member_stats
from gi_simulator.models import Buff
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, ER_TO_BURST, MAX_BURST_BONUS


def burst_bonus(context, request, skill, hit_context):
    owner = context.character.id
    if skill.damage_type != 'burst':
        observe(SOURCE, 'burst_bonus', owner_id=owner, reason='not_burst_damage')
        return []
    # gcsim AttackMod 在命中时读取充能：锁面板的爆发（如旋火轮）也随当前充能变化，不读快照
    live = request if request.stat_snapshot is None else request.model_copy(update={'stat_snapshot': None})
    energy_recharge = resolve_member_stats(live, request.caster_index, non_extra=True)['energy_recharge']
    bonus = min(MAX_BURST_BONUS, ER_TO_BURST * energy_recharge)  # 比例 × 25 即百分点
    return [collected(Buff(name='绝缘之旗印·爆发增伤', damage_bonus=bonus, damage_types=['burst']),
                      SOURCE, 'burst_bonus', owner_id=owner)]


class Emblem(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现爆发命中的动态增伤。"""

    def hit_buffs(self, context, request, skill, hit_context):
        return burst_bonus(context, request, skill, hit_context)
