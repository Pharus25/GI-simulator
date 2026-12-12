"""Named combat rules; return descriptions without mutating caller state."""
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models.events import EnergyEvent, StateEvent
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffects
from .definition import PARTICLE_COUNT
from ...explanation import explain


def trigger_critical_particles(context, request, skill, result, hit_context):
    # 西风剑、西风长枪、西风秘典等同效果武器共用本规则；来源与逐段输入按所装备的武器键区分。
    SOURCE = f'weapon:{context.weapon.key}'
    effects = EquipmentEffects()
    reason = 'holder_off_field' if context.off_field else 'hit_missed' if not hit_context.hit else 'hit_not_critical' if not (hit_context.critical or context.weapon.always_proc) else None
    if reason:
        explain(
            SOURCE,
            'critical_particles',
            owner_id=context.character.id,
            triggered=False,
            reason=reason
        )
        return effects
    meta, _, _, (probability_percent, cooldown) = resolve_weapon_properties(context.weapon)
    if equipment_input(
        hit_context,
        context.character.id,
        SOURCE,
        hit=True
    ).ready is None:
        raise ValueError('Favonius critical hit requires explicit favonius_ready')
    if not equipment_input(
        hit_context,
        context.character.id,
        SOURCE,
        hit=True
    ).ready:
        explain(
            SOURCE,
            'critical_particles',
            owner_id=context.character.id,
            triggered=False,
            reason='cooldown_not_ready'
        )
        return effects
    if probability_percent < 100 and not context.weapon.always_proc and equipment_input(
        hit_context,
        context.character.id,
        SOURCE,
        hit=True
    ).proc is None:
        raise ValueError('Favonius requires an explicit probability outcome')
    if equipment_input(
        hit_context,
        context.character.id,
        SOURCE,
        hit=True
    ).proc is False:
        explain(
            SOURCE,
            'critical_particles',
            owner_id=context.character.id,
            triggered=False,
            reason='probability_failed'
        )
        return effects
    identity = context.character.id
    explain(
        SOURCE,
        'critical_particles',
        owner_id=identity,
        particles=PARTICLE_COUNT,
        cooldown=cooldown,
        probability=probability_percent / 100
    )
    effects.energy_events.append(
        EnergyEvent(
            kind='particles',
            source_id=identity,
            amount=PARTICLE_COUNT,
            element='neutral',
            reason=f'{meta["name"]}·顺风而行',
            cooldown=cooldown,
            probability=probability_percent / 100
        )
    )
    effects.state_events.append(
        StateEvent(
            source_id=identity,
            key='favonius.cooldown',
            operation='activate',
            duration=cooldown
        )
    )
    return effects
