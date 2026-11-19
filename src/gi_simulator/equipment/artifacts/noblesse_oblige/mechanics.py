"""昔日宗室之仪：施放元素爆发时为全队施加不可叠加的攻击力提升；二件套由 ARTIFACT_RULES 收集。

gcsim 中部分角色的爆发不享受装备者自己的四件套（其 hacks 列表）；本实现在施放时立即生效，未模拟该特例。
"""
from gi_simulator.models import AppliedEffect, Buff, SkillAction
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, PARTY_ATTACK, PARTY_DURATION, EXCLUSIVE_GROUP


def is_burst_cast(request):
    if isinstance(request.action, SkillAction):
        # 约定：只有施放元素爆发的动作键以 burst 开头（见 EXTENDING.md）。
        return request.action.key.startswith('burst')
    return request.cast_type == 'burst'


def grant_party_attack(context, request):
    identity = context.character.id
    if not is_burst_cast(request) or request.followup is not None:
        explain(SOURCE, 'party_attack', owner_id=identity, triggered=False,
                reason='followup_action' if request.followup is not None else 'not_burst_cast')
        return EquipmentEffects()
    explain(SOURCE, 'party_attack', owner_id=identity, duration=PARTY_DURATION)
    return EquipmentEffects(applied_effects=[
        AppliedEffect(effect_id='noblesseoblige', exclusive_group=EXCLUSIVE_GROUP, strength=PARTY_ATTACK,
                      source_id=identity, target='member', target_index=index, duration=PARTY_DURATION,
                      buff=collected(Buff(name='昔日宗室之仪·攻击力', attack_percent=PARTY_ATTACK), SOURCE,
                                     'party_attack', owner_id=identity),
                      origin=effect_origin(SOURCE, 'party_attack', identity))
        for index in range(len(request.party))])


class NoblesseOblige(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现施放爆发的全队效果。"""

    def on_cast(self, context, request):
        return grant_party_attack(context, request)
