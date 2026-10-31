from gi_simulator.models import Buff, SkillAction
from gi_simulator.equipment.models import AzurelightState
from gi_simulator.models.events import StateEvent
from gi_simulator.equipment.weapons.builds import _properties
from ..common import current_energy
from ..types import EquipmentEffect, EquipmentEffects, StateChange


class Azurelight(EquipmentEffect):
    def collect_buffs(self, context):
        if not context.state.effect('weapon:azurelight').active:
            return []
        meta, _, _, ranks = _properties(context.weapon)
        buffs = [Buff(name=f"{meta['name']}·战技后攻击加成", attack_percent=ranks[0])]
        if current_energy(context.character, context.state) == 0:
            buffs.append(Buff(name=f"{meta['name']}·零能量加成", attack_percent=ranks[1], crit_damage=ranks[2]))
        return buffs

    def on_cast(self, context, request):
        cast = request.cast_type
        if isinstance(request.action, SkillAction):
            cast = 'skill' if request.action.key in ('skill', 'skill_hold') else None
        if cast != 'skill' or request.followup is not None:
            return EquipmentEffects()
        identity = context.character.id
        return EquipmentEffects(
            state_changes=[StateChange(identity, 'weapon:azurelight', AzurelightState(active=True))],
            state_events=[StateEvent(source_id=identity, key='azurelight_active', operation='refresh', duration=12)],
        )


from .validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    parsed = percentages(values, 3)
    check_description(entry, f'施放元素战技后的12秒内，攻击力提升{values[0]}。持续期间，装备者的元素能量为0时，攻击力还会提升{values[1]}，且暴击伤害提升{values[2]}。')
    return parsed


def passive_summary(ranks):
    return dict(attack_percent=ranks[0], zero_energy_attack_percent=ranks[1], zero_energy_crit_damage=ranks[2], duration=12)
