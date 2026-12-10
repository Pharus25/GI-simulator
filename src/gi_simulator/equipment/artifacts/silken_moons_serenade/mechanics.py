"""纺月的夜歌：月辉明光·崇信；二件套由 ARTIFACT_RULES 收集。

全队效果按种类分组（``DEVOTION_GROUP``），多名装备者不叠加。没有月兆时不产生效果（gcsim 同）。
"""
from enka.enums.gi import Element
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionModifier
from gi_simulator.skills.lunar import moonsign_level
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, DEVOTION_NAME, DEVOTION_DURATION, DEVOTION_MASTERY, GLEAMING_MOON_BONUS, DEVOTION_GROUP

LUNAR = frozenset({Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE})


def grant_devotion(context, request):
    identity = context.character.id
    mastery = DEVOTION_MASTERY.get(min(2, moonsign_level(request)))
    if mastery is None:
        explain(SOURCE, 'devotion', owner_id=identity, triggered=False, reason='no_moonsign')
        return EquipmentEffects()
    explain(SOURCE, 'devotion', owner_id=identity, mastery=mastery, duration=DEVOTION_DURATION)
    origin = effect_origin(SOURCE, 'devotion', identity)
    return EquipmentEffects(applied_effects=[
        AppliedEffect(effect_id='silkenmoonsserenade', exclusive_group=DEVOTION_GROUP, strength=mastery,
                      source_id=identity, target='member', target_index=index, duration=DEVOTION_DURATION, origin=origin,
                      buff=collected(Buff(name=DEVOTION_NAME, elemental_mastery=mastery, reaction_modifiers=[
                          ReactionModifier(name=f'{DEVOTION_NAME}·月曜增伤', reactions=set(LUNAR),
                                           damage_bonus=GLEAMING_MOON_BONUS)]), SOURCE, 'devotion', owner_id=identity))
        for index in range(len(request.party))])


def on_hit(context, request, skill, result, hit_context):
    if not hit_context.hit or skill.element == Element.NONE:
        return EquipmentEffects()
    return grant_devotion(context, request)


def on_reaction_damage(context, request, event):
    if event.source_id != context.character.id or event.result.breakdown.element == Element.NONE:
        return EquipmentEffects()
    return grant_devotion(context, request)


class SilkenMoonsSerenade(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def on_hit(self, context, request, skill, result, hit_context):
        return on_hit(context, request, skill, result, hit_context)

    def on_reaction_damage(self, context, request, event):
        return on_reaction_damage(context, request, event)
