"""深林的记忆：战技 / 爆发命中后草元素减抗；二件套由 ARTIFACT_RULES 收集。"""
from enka.enums.gi import Element
from gi_simulator.models import AppliedEffect, Buff
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, SHRED, SHRED_DURATION


def shred(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit or skill.damage_type not in ('skill', 'burst'):
        return EquipmentEffects()
    explain(SOURCE, 'shred', owner_id=identity, duration=SHRED_DURATION)
    return EquipmentEffects(applied_effects=[AppliedEffect(
        effect_id='deepwoodmemories', exclusive_group='deepwoodmemories', strength=SHRED, source_id=identity,
        target='enemy', duration=SHRED_DURATION, origin=effect_origin(SOURCE, 'shred', identity),
        buff=collected(Buff(name='深林的记忆·减抗', elemental_resistance_shred={Element.DENDRO: SHRED}), SOURCE, 'shred',
                       owner_id=identity))])


class DeepwoodMemories(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return shred(context, request, skill, result, hit_context)
