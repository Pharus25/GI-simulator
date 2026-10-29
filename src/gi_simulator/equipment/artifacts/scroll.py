from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import ReactionEvent, NightsoulBurstEvent, EnergyEvent
from ..types import EquipmentEffect, EquipmentEffects


class Scroll(EquipmentEffect):
    def on_event(self, context, request, event):
        effects = EquipmentEffects()
        identity = context.character.id
        if isinstance(event, NightsoulBurstEvent):
            effects.energy_events.append(EnergyEvent(kind='direct_energy', source_id=identity,
                target_id=identity, amount=6, reason='烬城勇者绘卷二件套'))
        if (not isinstance(event, ReactionEvent) or event.source_id != identity
                or context.artifacts.sets['scrolloftheheroofcindercity'] < 4
                or context.character.element not in event.elements):
            return effects
        for bonus, duration in ([(12, 15), (28, 20)] if event.nightsoul_blessing else [(12, 15)]):
            for element in event.elements:
                group = f'scroll.{bonus}.{element.name.lower()}'
                effects.applied_effects.extend(AppliedEffect(effect_id=group, source_id=identity,
                    target='member', target_index=i, duration=duration,
                    exclusive_group=group, strength=bonus,
                    buff=Buff(name=f'烬城勇者绘卷·{bonus}%', elemental_damage_bonus={element: bonus}))
                    for i in range(len(request.party)))
        return effects
