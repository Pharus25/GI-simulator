"""Skill activation and zero-energy qualification are separate rules."""
from gi_simulator.models import SkillAction
from gi_simulator.models.events import StateEvent
from ...common import current_energy
from ...types import EquipmentEffects, StateChange
from ...explanation import explain, collected, observe
from ..builds import resolve_weapon_properties
from .models import AzurelightState
from .definition import SOURCE, SKILL_WINDOW_DURATION
from .buffs import skill_attack_bonus, zero_energy_bonus


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        observe(SOURCE, 'skill_window', owner_id=context.character.id, reason='inactive')
        return []
    meta, _, _, ranks = resolve_weapon_properties(context.weapon)
    attack_bonus, zero_energy_attack, zero_energy_crit_damage = ranks
    buffs = [
        collected(
            skill_attack_bonus(attack_bonus, meta['name']),
            SOURCE,
            'skill_window',
            owner_id=context.character.id
        )
    ]
    if current_energy(context.character, context.state) == 0:
        buffs.append(
            collected(
                zero_energy_bonus(zero_energy_attack, zero_energy_crit_damage, meta['name']),
                SOURCE,
                'zero_energy',
                owner_id=context.character.id
            )
        )
    else:
        observe(SOURCE, 'zero_energy', owner_id=context.character.id, reason='energy_not_zero')
    return buffs


def activate_skill_window(context, request):
    cast = request.cast_type
    if isinstance(request.action, SkillAction):
        cast = 'skill' if request.action.key in ('skill', 'skill_hold') else None
    if cast != 'skill' or request.followup is not None:
        explain(
            SOURCE,
            'skill_window',
            owner_id=context.character.id,
            triggered=False,
            reason='not_skill_cast' if cast != 'skill' else 'followup_action'
        )
        return EquipmentEffects()
    identity = context.character.id
    explain(
        SOURCE,
        'skill_window',
        owner_id=identity,
        state_after={'active': True},
        duration=SKILL_WINDOW_DURATION
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, AzurelightState(active=True))],
        state_events=[
            StateEvent(
                source_id=identity,
                key='azurelight_active',
                operation='refresh',
                duration=SKILL_WINDOW_DURATION
            )
        ]
    )
