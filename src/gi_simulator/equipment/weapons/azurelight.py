from gi_simulator.models import Buff, SkillAction
from gi_simulator.equipment.models import AzurelightState
from gi_simulator.models.combat_state import StateEvent
from gi_simulator.equipment.weapons.builds import _properties
from ..common import current_energy
from ..types import EquipmentEffect, EquipmentEffects, StateChange


class Azurelight(EquipmentEffect):
    def collect_buffs(self, context):
        if not context.state.azurelight.active:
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
            state_changes=[StateChange(identity, AzurelightState(active=True))],
            state_events=[StateEvent(source_id=identity, key='azurelight_active', operation='refresh', duration=12)],
        )
