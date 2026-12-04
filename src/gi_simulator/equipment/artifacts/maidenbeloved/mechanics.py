"""被怜爱的少女：施放元素战技或爆发时为全队施加不可叠加的受治疗加成；二件套由 ARTIFACT_RULES 收集。

gcsim 在 OnSkill / OnBurst 时要求装备者是场上角色，效果为每名角色的 HealBonusMod（作用于受治疗者）。
"""
from gi_simulator.models import AppliedEffect, Buff
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, KEY, PARTY_INCOMING_HEALING, PARTY_DURATION, EXCLUSIVE_GROUP


def _holder_active(context, request):
    return request.party[request.active_index].character.id == context.character.id


def grant_party_incoming_healing(context, request):
    identity = context.character.id
    if cast_kind(request) not in ('skill', 'burst'):
        explain(SOURCE, 'party_incoming_healing', owner_id=identity, triggered=False, reason='not_skill_or_burst_cast')
        return EquipmentEffects()
    if request.followup is not None or not _holder_active(context, request):
        explain(SOURCE, 'party_incoming_healing', owner_id=identity, triggered=False,
                reason='followup_action' if request.followup is not None else 'holder_not_active')
        return EquipmentEffects()
    explain(SOURCE, 'party_incoming_healing', owner_id=identity, duration=PARTY_DURATION)
    return EquipmentEffects(applied_effects=[
        AppliedEffect(effect_id=KEY, exclusive_group=EXCLUSIVE_GROUP, strength=PARTY_INCOMING_HEALING,
                      source_id=identity, target='member', target_index=index, duration=PARTY_DURATION,
                      buff=collected(Buff(name='被怜爱的少女·受治疗加成', incoming_healing_bonus=PARTY_INCOMING_HEALING),
                                     SOURCE, 'party_incoming_healing', owner_id=identity),
                      origin=effect_origin(SOURCE, 'party_incoming_healing', identity))
        for index in range(len(request.party))])


class Maidenbeloved(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现施放战技 / 爆发的全队效果。"""

    def on_cast(self, context, request):
        return grant_party_incoming_healing(context, request)
