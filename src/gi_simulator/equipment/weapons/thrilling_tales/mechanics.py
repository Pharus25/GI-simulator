"""Named combat rules; return descriptions without mutating caller state."""
from gi_simulator.models import AppliedEffect
from gi_simulator.models.events import StateEvent
from .models import ThrillingTalesState
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffects, StateChange
from .definition import SOURCE, BUFF_DURATION, COOLDOWN_DURATION
from .buffs import inherited_attack_bonus
from ...explanation import explain, collected, effect_origin


def grant_switch_attack(context, request, next_active_index):
    if not context.state.effect('weapon:thrillingtalesofdragonslayers').ready:
        explain(
            SOURCE,
            'switch_attack',
            owner_id=context.character.id,
            triggered=False,
            reason='cooldown_not_ready'
        )
        return EquipmentEffects()
    attack_bonus = resolve_weapon_properties(context.weapon)[3][0]
    identity = context.character.id
    explain(
        SOURCE,
        'switch_attack',
        owner_id=identity,
        target_id=request.party[next_active_index].character.id,
        duration=BUFF_DURATION,
        cooldown=COOLDOWN_DURATION
    )
    return EquipmentEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'switch_attack', context.character.id),
                effect_id='thrilling_tales',
                source_id=identity,
                target='member',
                target_index=next_active_index,
                duration=BUFF_DURATION,
                exclusive_group='thrilling_tales',
                strength=attack_bonus,
                buff=collected(
                    inherited_attack_bonus(attack_bonus),
                    SOURCE,
                    'switch_attack',
                    owner_id=context.character.id
                )
            )
        ],
        state_changes=[
            StateChange(
                identity,
                'weapon:thrillingtalesofdragonslayers',
                ThrillingTalesState(ready=False)
            )
        ],
        state_events=[
            StateEvent(
                source_id=identity,
                key='thrilling_tales.cooldown',
                operation='activate',
                duration=COOLDOWN_DURATION,
                target_id=request.party[next_active_index].character.id
            )
        ]
    )
