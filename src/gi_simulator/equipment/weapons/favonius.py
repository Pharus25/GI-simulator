from gi_simulator.models.events import EnergyEvent
from gi_simulator.models.combat_state import StateEvent
from .builds import _properties
from ..types import EquipmentEffect, EquipmentEffects


class FavoniusSword(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        effects = EquipmentEffects()
        if context.off_field or not hit_context.hit or not hit_context.critical:
            return effects
        _, _, _, ranks = _properties(context.weapon)
        if hit_context.favonius_ready is None:
            raise ValueError('Favonius critical hit requires explicit favonius_ready')
        if not hit_context.favonius_ready:
            return effects
        if ranks[0] < 100 and hit_context.favonius_proc is None:
            raise ValueError('Favonius requires an explicit probability outcome')
        if hit_context.favonius_proc is False:
            return effects
        identity = context.character.id
        effects.energy_events.append(EnergyEvent(kind='particles', source_id=identity, amount=3,
            element='neutral', reason='西风剑·顺风而行', cooldown=ranks[1], probability=ranks[0] / 100))
        effects.state_events.append(StateEvent(source_id=identity, key='favonius.cooldown',
                                              operation='activate', duration=ranks[1]))
        return effects
