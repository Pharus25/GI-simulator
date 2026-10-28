from gi_simulator.models import Buff, AppliedEffect
from gi_simulator.data.weapons import HEALING_BUFF_DURATION
from gi_simulator.equipment.weapons.builds import _properties
from ..types import EquipmentEffect, EquipmentEffects


class SymphonistOfScents(EquipmentEffect):
    def collect_buffs(self, context):
        _, _, _, ranks = _properties(context.weapon)
        return [Buff(name='武器攻击力被动（含当前前后台条件）',
                     attack_percent=ranks[0] + (ranks[1] if context.off_field else 0))]

    def after_healing(self, context, request, healings):
        if not healings:
            return EquipmentEffects()
        _, _, _, ranks = _properties(context.weapon)
        targets = {request.caster_index, *(healing.target_index for healing in healings)}
        return EquipmentEffects(applied_effects=[AppliedEffect(
            effect_id='symphonistofscents.sweet_echo', source_id=context.character.id,
            target='member', target_index=index, duration=HEALING_BUFF_DURATION,
            buff=Buff(name='甘美回奏', attack_percent=ranks[2]),
        ) for index in sorted(targets)])
