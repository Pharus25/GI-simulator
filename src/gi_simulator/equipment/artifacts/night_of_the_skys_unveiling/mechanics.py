"""穹境示现之夜：月辉明光·蓄念；二件套由 ARTIFACT_RULES 收集。

「月辉明光」的月曜增伤作为全队效果施加，按效果种类分组（``INTENT_GROUP``），多名装备者不叠加。
"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills.lunar import moonsign_level
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, INTENT_NAME, INTENT_DURATION, INTENT_CRIT_RATE, GLEAMING_MOON_BONUS, INTENT_GROUP

LUNAR = frozenset({Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE})


def grant_intent(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.reaction not in LUNAR:
        return EquipmentEffects()
    holder = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if holder != request.active_index:
        explain(SOURCE, 'intent', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    crit = INTENT_CRIT_RATE.get(min(2, moonsign_level(request)), 0)
    explain(SOURCE, 'intent', owner_id=identity, crit_rate=crit, duration=INTENT_DURATION)
    origin = effect_origin(SOURCE, 'intent', identity)
    effects = [AppliedEffect(effect_id='nightoftheskysunveiling.bonus', exclusive_group=INTENT_GROUP,
                             strength=GLEAMING_MOON_BONUS, source_id=identity, target='member', target_index=index,
                             duration=INTENT_DURATION, origin=origin,
                             buff=collected(Buff(name=f'{INTENT_NAME}·月曜增伤', reaction_modifiers=[ReactionModifier(
                                 name=f'{INTENT_NAME}·月曜增伤', reactions=set(LUNAR), damage_bonus=GLEAMING_MOON_BONUS)]),
                                 SOURCE, 'intent', owner_id=identity))
               for index in range(len(request.party))]
    if crit:
        effects.append(AppliedEffect(effect_id='nightoftheskysunveiling.crit', source_id=identity, target='member',
                                     target_index=holder, duration=INTENT_DURATION, origin=origin,
                                     buff=collected(Buff(name=INTENT_NAME, crit_rate=crit), SOURCE, 'intent',
                                                    owner_id=identity)))
    return EquipmentEffects(applied_effects=effects)


class NightOfTheSkysUnveiling(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def on_event(self, context, request, event):
        return grant_intent(context, request, event)
