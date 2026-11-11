"""Reserve skill qualification and explicit two-second entry window."""
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from .models import GoldenTroupeState
from .definition import SOURCE, RESERVE_SKILL_BONUS, ENTRY_WINDOW_DURATION
from .buffs import reserve_skill_bonus


def collect_passive_buffs(context):
    eligible = context.damage_type == 'skill' and (
        context.off_field or context.state.effect(SOURCE).recent_switch
    )
    if eligible:
        return [
            collected(
                reserve_skill_bonus(RESERVE_SKILL_BONUS),
                SOURCE,
                'reserve_skill',
                owner_id=context.character.id
            )
        ]
    observe(
        SOURCE,
        'reserve_skill',
        owner_id=context.character.id,
        reason='not_skill_damage' if context.damage_type != 'skill' else 'not_reserve_or_entry_window'
    )
    return []


def update_switch_window(context, *, entering):
    identity = context.character.id
    explain(SOURCE, 'entry_window', owner_id=identity, state_after={'recent_switch': entering})
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, GoldenTroupeState(recent_switch=entering))],
        state_events=[
            StateEvent(
                source_id=identity,
                key='golden_troupe.recent_switch',
                operation='refresh' if entering else 'clear',
                duration=ENTRY_WINDOW_DURATION if entering else None
            )
        ]
    )
