from gi_simulator.models import Buff, AppliedEffect
from gi_simulator.equipment.weapons.builds import _properties
from ..types import EquipmentEffect, EquipmentEffects


HEALING_BUFF_DURATION = 3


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


from .validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    expected = (f'攻击力提升{values[0]}；当装备此武器的角色处于队伍后台时，攻击力额外提升{values[1]}。'
                f'进行治疗后，装备者与受到治疗的角色会获得「甘美回奏」的效果，攻击力提升{values[2]}，持续3秒。装备者处于队伍后台时，依然能触发上述效果。')
    check_description(entry, expected)
    return parsed


def passive_summary(ranks):
    return dict(attack_percent=ranks[0], off_field_attack_percent=ranks[1], healing_attack_percent=ranks[2], healing_duration=3)
