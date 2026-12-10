"""悠古的磐岩：四件套全队元素伤害加成；二件套由 ARTIFACT_RULES['automatic'] 自动收集。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, ShieldEvent
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, KEY, PARTY_ELEMENTAL_BONUS, DURATION, EXCLUSIVE_GROUP


def _holder_active(context, request):
    return request.party[request.active_index].character.id == context.character.id


def grant_party_elemental_bonus(context, request, event):
    """装备者在场时收到结晶护盾或月结晶反应事件，为全队施加 35% 对应元素伤害加成（10 秒，新触发覆盖旧元素）。"""
    identity = context.character.id
    if isinstance(event, ShieldEvent) and event.shield_type == 'crystallize':
        if not _holder_active(context, request):
            explain(SOURCE, 'party_elemental_bonus', owner_id=identity, triggered=False, reason='holder_not_active')
            return EquipmentEffects()
        if event.element is None:
            explain(SOURCE, 'party_elemental_bonus', owner_id=identity, triggered=False, reason='missing_element')
            return EquipmentEffects()
        element = event.element
        reason = 'crystallize_shield'
    elif isinstance(event, ReactionEvent) and event.reaction == Reaction.LUNAR_CRYSTALLIZE:
        if not _holder_active(context, request):
            explain(SOURCE, 'party_elemental_bonus', owner_id=identity, triggered=False, reason='holder_not_active')
            return EquipmentEffects()
        # gcsim archaic.go: OnLunarCrystallize 固定施加水元素伤害加成
        element = 'hydro'
        reason = 'lunar_crystallize'
    else:
        return EquipmentEffects()

    explain(SOURCE, 'party_elemental_bonus', owner_id=identity, reason=reason, element=element, duration=DURATION)
    return EquipmentEffects(applied_effects=[
        AppliedEffect(
            effect_id=KEY,
            exclusive_group=EXCLUSIVE_GROUP,
            strength=PARTY_ELEMENTAL_BONUS,
            source_id=identity,
            target='member',
            target_index=index,
            duration=DURATION,
            buff=collected(
                Buff(name='悠古的磐岩·元素伤害加成', elemental_damage_bonus={element: PARTY_ELEMENTAL_BONUS}),
                SOURCE,
                'party_elemental_bonus',
                owner_id=identity,
            ),
            origin=effect_origin(SOURCE, 'party_elemental_bonus', identity),
        )
        for index in range(len(request.party))
    ])


class Archaicpetra(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套事件效果。"""

    def on_event(self, context, request, event):
        return grant_party_elemental_bonus(context, request, event)
