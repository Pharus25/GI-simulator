"""四风原典：在场叠层加成与离场清空；定时叠层见 battle.py。"""
from gi_simulator.models import Buff
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if state.stacks <= 0:
        return []
    meta, _, _, (per_stack,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}×{state.stacks}',
            all_elemental_damage_bonus=per_stack * state.stacks,
        ),
        SOURCE,
        'stacks',
        owner_id=context.character.id,
    )]


def clear_on_leave(context, *, entering):
    if entering:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.stacks == 0:
        return EquipmentEffects()
    identity = context.character.id
    new_state = state.model_copy(update={'stacks': 0})
    explain(SOURCE, 'switch', owner_id=identity, stacks=0)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, new_state)])


class LostPrayerToTheSacredWinds(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_switch(self, context, *, entering):
        return clear_on_leave(context, entering=entering)
