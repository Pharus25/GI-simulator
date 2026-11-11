"""Independent zero-energy bonuses and opposite-type lockout."""
from gi_simulator.models.events import StateEvent
from ...common import current_energy
from ...types import EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from .definition import SOURCE, ZERO_ENERGY_BONUS, LOCKOUT_DURATION
from .buffs import zero_energy_damage_bonus


def collect_passive_buffs(context):
    kind = context.damage_type
    if kind not in ('normal', 'burst') or current_energy(context.character, context.state) != 0:
        observe(
            SOURCE,
            'zero_energy',
            owner_id=context.character.id,
            reason='ineligible_damage_type' if kind not in ('normal', 'burst') else 'energy_not_zero'
        )
        return []
    state = context.state.effect(SOURCE)
    if getattr(state, kind + '_blocked'):
        observe(
            SOURCE,
            'zero_energy',
            owner_id=context.character.id,
            reason='opposite_damage_lockout',
            damage_type=kind
        )
        return []
    return [
        collected(
            zero_energy_damage_bonus(kind, ZERO_ENERGY_BONUS),
            SOURCE,
            'zero_energy',
            owner_id=context.character.id
        )
    ]


def block_opposite_damage_bonus(context, skill, result):
    if result.non_critical <= 0 or skill.damage_type not in ('normal', 'burst'):
        explain(
            SOURCE,
            'opposite_lockout',
            owner_id=context.character.id,
            triggered=False,
            reason='no_positive_damage' if result.non_critical <= 0 else 'ineligible_damage_type'
        )
        return EquipmentEffects()
    field = 'burst_blocked' if skill.damage_type == 'normal' else 'normal_blocked'
    state = context.state.effect(SOURCE).model_copy(deep=True)
    before = state.model_dump()
    setattr(state, field, True)
    identity = context.character.id
    explain(
        SOURCE,
        'opposite_lockout',
        owner_id=identity,
        state_before=before,
        state_after=state.model_dump(),
        duration=LOCKOUT_DURATION
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state)],
        state_events=[
            StateEvent(
                source_id=identity,
                key=f'finale_{field}',
                operation='refresh',
                duration=LOCKOUT_DURATION
            )
        ]
    )
