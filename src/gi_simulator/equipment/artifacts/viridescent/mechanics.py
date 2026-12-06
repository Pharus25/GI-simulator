"""翠绿之影：扩散/星扩散反应加成与按扩散元素的减抗；二件套由 ARTIFACT_RULES 收集。"""
from gi_simulator.engine.action_log import ELEMENT_LABELS
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent
from gi_simulator.models.reactions import ReactionModifier
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import (SOURCE, KEY, SWIRL_BONUS, STELLAR_SWIRL_BONUS, RESISTANCE_SHRED, SHRED_DURATION,
                         SWIRL_ELEMENTS)


def four_pieces(context):
    return context.artifacts is not None and context.artifacts.sets.get(KEY, 0) >= 4


def collect_passive_buffs(context):
    if not four_pieces(context):
        return []
    owner = context.character.id
    buff = Buff(name='翠绿之影·扩散反应', reaction_modifiers=[
        ReactionModifier(name='翠绿之影·扩散', reactions={Reaction.SWIRL}, damage_bonus=SWIRL_BONUS),
        ReactionModifier(name='翠绿之影·星扩散', reactions={Reaction.STELLAR_SWIRL}, damage_bonus=STELLAR_SWIRL_BONUS),
    ])
    return [collected(buff, SOURCE, 'swirl_bonus', owner_id=owner)]


def shred_on_swirl(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.source_id != identity:
        return EquipmentEffects()
    if event.reaction == Reaction.STELLAR_SWIRL:
        elements = ['cryo']
    elif event.reaction == Reaction.SWIRL:
        elements = [e.name.lower() for e in event.elements if e.name.lower() in SWIRL_ELEMENTS]
    else:
        return EquipmentEffects()
    return shred(context, elements)


def shred_on_swirl_damage(context, request, event):
    """持有者的扩散伤害命中敌人时同样降低对应元素抗性（gcsim 的 OnEnemyDamage 路径）：覆盖不经敌人扩散反应的扩散攻击，
    如琴的蒲公英领域扩散角色自身元素后的范围攻击；经由扩散反应的伤害与反应事件同帧，重复施加只刷新同一效果。"""
    breakdown = event.result.breakdown
    if event.source_id != context.character.id or breakdown.reaction != Reaction.SWIRL:
        return EquipmentEffects()
    element = breakdown.element.name.lower()
    return shred(context, [element] if element in SWIRL_ELEMENTS else [])


def shred(context, elements):
    identity = context.character.id
    if not elements:
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'shred', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    effects = EquipmentEffects()
    for element in elements:
        explain(SOURCE, 'shred', owner_id=identity, element=element, duration=SHRED_DURATION)
        effects.applied_effects.append(AppliedEffect(
            effect_id=f'viridescent.{element}', exclusive_group=f'viridescent.{element}', strength=RESISTANCE_SHRED,
            source_id=identity, target='enemy', duration=SHRED_DURATION,
            buff=collected(Buff(name=f'翠绿之影·{ELEMENT_LABELS[element]}减抗', elemental_resistance_shred={element: RESISTANCE_SHRED}),
                           SOURCE, 'shred', owner_id=identity),
            origin=effect_origin(SOURCE, 'shred', identity)))
    return effects


class Viridescent(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集；反应加成与减抗在这里实现。"""

    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return shred_on_swirl(context, request, event)

    def on_reaction_damage(self, context, request, event):
        return shred_on_swirl_damage(context, request, event)
