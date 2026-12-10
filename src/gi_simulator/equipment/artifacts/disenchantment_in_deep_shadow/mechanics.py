"""影中沉凝的幻灭：超导与星超导伤害加成、命中超导影响下的敌人时的暴击率；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect
from ...explanation import collected, observe
from .definition import SOURCE, SUPERCONDUCT_BONUS, STELLAR_CONDUCT_BONUS, CRIT_RATE, SHRED_EFFECT_ID


def collect_passive_buffs(context):
    buff = Buff(name='影中沉凝的幻灭·超导反应', reaction_modifiers=[
        ReactionModifier(name='影中沉凝的幻灭·超导', reactions={Reaction.SUPERCONDUCT}, damage_bonus=SUPERCONDUCT_BONUS),
        ReactionModifier(name='影中沉凝的幻灭·星超导', reactions={Reaction.STELLAR_CONDUCT},
                         damage_bonus=STELLAR_CONDUCT_BONUS)])
    return [collected(buff, SOURCE, 'reaction_bonus', owner_id=context.character.id)]


def hit_crit_bonus(context, request, skill, hit_context):
    owner = context.character.id
    if not any(isinstance(e, AppliedEffect) and e.effect_id == SHRED_EFFECT_ID for e in request.enemy_buffs):
        observe(SOURCE, 'crit', owner_id=owner, reason='enemy_not_affected_by_superconduct')
        return []
    return [collected(Buff(name='影中沉凝的幻灭·超导影响', crit_rate=CRIT_RATE), SOURCE, 'crit', owner_id=owner)]


class DisenchantmentInDeepShadow(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集；反应加成与命中暴击率在这里实现。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def hit_buffs(self, context, request, skill, hit_context):
        return hit_crit_bonus(context, request, skill, hit_context)
