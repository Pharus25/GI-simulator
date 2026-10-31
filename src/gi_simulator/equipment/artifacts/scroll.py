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


def validate_record(data):
    if (data['effect2Pc'], data['effect4Pc']) != ('队伍中附近的角色触发「夜魂迸发」时，装备者恢复6点元素能量。', '装备者触发其对应元素类型的相关反应后，队伍中附近的所有角色的该元素反应相关的元素伤害加成提升12%，持续15秒。若触发该效果时，装备者处于夜魂加持状态下，还将使队伍中附近的所有角色的与该元素反应相关的元素伤害加成提升28%，持续20秒。装备者处于后台时也能触发上述效果。同名圣遗物套装产生的伤害加成效果无法叠加。'):
        raise ValueError('Artifact description changed; review calculation rules')
