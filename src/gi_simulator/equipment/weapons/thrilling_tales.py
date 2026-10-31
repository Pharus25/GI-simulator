from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.equipment.models import ThrillingTalesState
from .builds import _properties
from ..types import EquipmentEffect, EquipmentEffects, StateChange


class ThrillingTales(EquipmentEffect):
    def on_transition(self, context, request, next_active_index):
        if not context.state.effect('weapon:thrillingtalesofdragonslayers').ready:
            return EquipmentEffects()
        _, _, _, ranks = _properties(context.weapon)
        identity = context.character.id
        return EquipmentEffects(
            applied_effects=[AppliedEffect(effect_id='thrilling_tales', source_id=identity,
                target='member', target_index=next_active_index, duration=10,
                exclusive_group='thrilling_tales', strength=ranks[0],
                buff=Buff(name='讨龙英杰谭·传承', attack_percent=ranks[0]))],
            state_changes=[StateChange(identity, 'weapon:thrillingtalesofdragonslayers', ThrillingTalesState(ready=False))],
            state_events=[StateEvent(source_id=identity, key='thrilling_tales.cooldown',
                operation='activate', duration=20, target_id=request.party[next_active_index].character.id)])


from .validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    if values != [f'{18 + rank * 6}%']:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'主动切换角色时，新登场的角色攻击力提升{values[0]}，持续10秒。该效果每20秒只能触发一次。')
    return [float(values[0].rstrip('%'))]


def passive_summary(ranks):
    return dict(attack_percent=ranks[0], duration=10, cooldown=20)
