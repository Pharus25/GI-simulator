"""教官：装备者在场触发元素反应后为全队提供元素精通；二件套由 ARTIFACT_RULES['automatic'] 自动收集。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import ReactionEvent
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, KEY, PARTY_MASTERY, DURATION, EXCLUSIVE_GROUP


def grant_party_mastery(context, request, event):
    """装备者在场触发元素反应后，全队元素精通提高 120 点，持续 8 秒；不叠加，重复触发刷新持续时间。"""
    identity = context.character.id
    if not isinstance(event, ReactionEvent):
        return EquipmentEffects()
    # gcsim 订阅 ReactionEventStartDelim..ReactionEventEndDelim，燃烧只在开始时发出 OnBurning。
    if event.ongoing:
        explain(SOURCE, 'party_mastery', owner_id=identity, triggered=False, reason='burning_already_active')
        return EquipmentEffects()
    if event.source_id != identity:
        explain(SOURCE, 'party_mastery', owner_id=identity, triggered=False, reason='reaction_not_from_holder')
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'party_mastery', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()

    explain(SOURCE, 'party_mastery', owner_id=identity, reaction=event.reaction.value, duration=DURATION)
    return EquipmentEffects(applied_effects=[
        AppliedEffect(
            effect_id=KEY,
            exclusive_group=EXCLUSIVE_GROUP,
            strength=PARTY_MASTERY,
            source_id=identity,
            target='member',
            target_index=index,
            duration=DURATION,
            buff=collected(
                Buff(name='教官·元素精通', elemental_mastery=PARTY_MASTERY),
                SOURCE,
                'party_mastery',
                owner_id=identity,
            ),
            origin=effect_origin(SOURCE, 'party_mastery', identity),
        )
        for index in range(len(request.party))
    ])


class Instructor(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套事件效果。"""

    def on_event(self, context, request, event):
        return grant_party_mastery(context, request, event)
