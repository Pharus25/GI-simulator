from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models.events import EnergyEvent, StateEvent
from .builds import _properties
from ..types import EquipmentEffect, EquipmentEffects


class FavoniusSword(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        effects = EquipmentEffects()
        if context.off_field or not hit_context.hit or not hit_context.critical:
            return effects
        _, _, _, ranks = _properties(context.weapon)
        if equipment_input(hit_context, context.character.id, 'weapon:favoniussword', hit=True).ready is None:
            raise ValueError('Favonius critical hit requires explicit favonius_ready')
        if not equipment_input(hit_context, context.character.id, 'weapon:favoniussword', hit=True).ready:
            return effects
        if ranks[0] < 100 and equipment_input(hit_context, context.character.id, 'weapon:favoniussword', hit=True).proc is None:
            raise ValueError('Favonius requires an explicit probability outcome')
        if equipment_input(hit_context, context.character.id, 'weapon:favoniussword', hit=True).proc is False:
            return effects
        identity = context.character.id
        effects.energy_events.append(EnergyEvent(kind='particles', source_id=identity, amount=3,
            element='neutral', reason='西风剑·顺风而行', cooldown=ranks[1], probability=ranks[0] / 100))
        effects.state_events.append(StateEvent(source_id=identity, key='favonius.cooldown',
                                              operation='activate', duration=ranks[1]))
        return effects


from .validation import percentages, check_description

def validate_passive(entry, rank):
    values = entry['values']
    if values != [f'{50 + rank * 10}%', str(13.5 - rank * 1.5).removesuffix('.0')]:
        raise ValueError('Weapon refinement parameters changed')
    check_description(entry, f'攻击造成暴击时，有{values[0]}的几率产生少量元素微粒，能为角色恢复6点元素能量。该效果每{values[1]}秒只能触发一次。')
    return [float(value.rstrip('%')) for value in values]


def passive_summary(ranks):
    return dict(probability=ranks[0] / 100, cooldown=ranks[1], particles=3)
