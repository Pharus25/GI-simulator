from gi_simulator.models import Buff
from gi_simulator.models.combat_state import StateEvent
from ..common import current_energy
from ..types import EquipmentEffect, EquipmentEffects, StateChange


class FinaleOfDeepGalleries(EquipmentEffect):
    def collect_buffs(self, context):
        if context.damage_type not in ('normal', 'burst'):
            return []
        if current_energy(context.character, context.state) != 0:
            return []
        state = context.state.finale
        return [Buff(name=f'深廊终曲4件·{label}', damage_bonus=60, damage_types=[kind])
                for kind, label, blocked in [('normal', '普攻', state.normal_blocked),
                                             ('burst', '爆发', state.burst_blocked)]
                if kind == context.damage_type and not blocked]

    def after_damage(self, context, skill, result):
        if result.non_critical <= 0 or skill.damage_type not in ('normal', 'burst'):
            return EquipmentEffects()
        field = 'burst_blocked' if skill.damage_type == 'normal' else 'normal_blocked'
        state = context.state.finale.model_copy(deep=True)
        setattr(state, field, True)
        identity = context.character.id
        return EquipmentEffects(
            state_changes=[StateChange(identity, state)],
            state_events=[StateEvent(source_id=identity, key=f'finale_{field}', operation='refresh', duration=6)],
        )
