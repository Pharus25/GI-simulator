"""如雷的盛怒：四件套反应修正；二件套由 ARTIFACT_RULES 收集，冷却缩减由按帧战斗处理。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect
from ...explanation import collected
from .definition import SOURCE, KEY, TRANSFORMATIVE_BONUS, AGGRAVATE_BONUS, LUNAR_STELLAR_BONUS

TRANSFORMATIVE = {Reaction.OVERLOADED, Reaction.ELECTRO_CHARGED, Reaction.SUPERCONDUCT, Reaction.HYPERBLOOM}
LUNAR_STELLAR = {Reaction.LUNAR_CHARGED, Reaction.STELLAR_CONDUCT}


def four_pieces(context):
    return context.artifacts is not None and context.artifacts.sets.get(KEY, 0) >= 4


def collect_passive_buffs(context):
    if not four_pieces(context):
        return []
    return [collected(Buff(name='如雷的盛怒·反应', reaction_modifiers=[
        ReactionModifier(name='如雷的盛怒·剧变反应', reactions=set(TRANSFORMATIVE), damage_bonus=TRANSFORMATIVE_BONUS),
        ReactionModifier(name='如雷的盛怒·超激化', reactions={Reaction.AGGRAVATE}, damage_bonus=AGGRAVATE_BONUS),
        ReactionModifier(name='如雷的盛怒·月感电星超导', reactions=set(LUNAR_STELLAR), damage_bonus=LUNAR_STELLAR_BONUS),
    ]), SOURCE, 'reactions', owner_id=context.character.id)]


class ThunderingFury(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)
