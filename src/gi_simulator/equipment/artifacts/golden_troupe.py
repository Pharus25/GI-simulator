from gi_simulator.models import Buff
from gi_simulator.equipment.models import GoldenTroupeState
from gi_simulator.models.events import StateEvent
from ..types import EquipmentEffect, EquipmentEffects, StateChange


class GoldenTroupe(EquipmentEffect):
    def collect_buffs(self, context):
        if context.damage_type == 'skill' and (context.off_field or context.state.effect('artifact:goldentroupe').recent_switch):
            return [Buff(name='黄金剧团后台/登场2秒内', damage_bonus=25, damage_types=['skill'])]
        return []

    def on_switch(self, context, *, entering):
        identity = context.character.id
        return EquipmentEffects(
            state_changes=[StateChange(identity, 'artifact:goldentroupe', GoldenTroupeState(recent_switch=entering))],
            state_events=[StateEvent(source_id=identity, key='golden_troupe.recent_switch',
                                    operation='refresh' if entering else 'clear',
                                    duration=2 if entering else None)],
        )
