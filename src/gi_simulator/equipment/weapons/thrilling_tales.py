from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.combat_state import StateEvent
from gi_simulator.equipment.models import ThrillingTalesState
from .builds import _properties
from ..types import EquipmentEffect, EquipmentEffects, StateChange


class ThrillingTales(EquipmentEffect):
    def on_transition(self, context, request, next_active_index):
        if not context.state.thrilling_tales.ready:
            return EquipmentEffects()
        _, _, _, ranks = _properties(context.weapon)
        identity = context.character.id
        return EquipmentEffects(
            applied_effects=[AppliedEffect(effect_id='thrilling_tales', source_id=identity,
                target='member', target_index=next_active_index, duration=10,
                exclusive_group='thrilling_tales', strength=ranks[0],
                buff=Buff(name='讨龙英杰谭·传承', attack_percent=ranks[0]))],
            state_changes=[StateChange(identity, ThrillingTalesState(ready=False))],
            state_events=[StateEvent(source_id=identity, key='thrilling_tales.cooldown',
                operation='activate', duration=20, target_id=request.party[next_active_index].character.id)])
