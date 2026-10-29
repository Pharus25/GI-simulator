from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.combat_state import StateEvent
from ..types import EquipmentEffect, EquipmentEffects


class Tenacity(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        effects = EquipmentEffects()
        if skill.damage_type != 'skill' or not hit_context.hit:
            return effects
        if hit_context.tenacity_ready is None:
            raise ValueError('Tenacity skill hit requires explicit tenacity_ready (0.5s gate)')
        if not hit_context.tenacity_ready:
            return effects
        identity = context.character.id
        effects.applied_effects = [AppliedEffect(effect_id='tenacity', source_id=identity,
            target='member', target_index=i, duration=3, exclusive_group='tenacity', strength=20,
            buff=Buff(name='千岩牢固四件套', attack_percent=20, shield_strength=30))
            for i in range(len(request.party))]
        effects.state_events.append(StateEvent(source_id=identity, key='tenacity.cooldown',
                                               operation='activate', duration=.5))
        return effects
