"""Named combat rules; return descriptions without mutating caller state."""
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import AppliedEffect
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffects
from .definition import SOURCE, ATTACK_BONUS, SHIELD_BONUS, BUFF_DURATION, TRIGGER_INTERVAL
from .buffs import party_skill_hit_bonus
from ...explanation import explain, collected, effect_origin


def trigger_skill_hit(context, request, skill, result, hit_context):
    effects = EquipmentEffects()
    if skill.damage_type != 'skill' or not hit_context.hit:
        explain(
            SOURCE,
            'skill_hit',
            owner_id=context.character.id,
            triggered=False,
            reason='not_skill_damage' if skill.damage_type != 'skill' else 'hit_missed'
        )
        return effects
    if equipment_input(
        hit_context,
        context.character.id,
        'artifact:tenacityofthemillelith',
        hit=True
    ).ready is None:
        raise ValueError('Tenacity skill hit requires explicit tenacity_ready (0.5s gate)')
    if not equipment_input(
        hit_context,
        context.character.id,
        'artifact:tenacityofthemillelith',
        hit=True
    ).ready:
        explain(
            SOURCE,
            'skill_hit',
            owner_id=context.character.id,
            triggered=False,
            reason='cooldown_not_ready'
        )
        return effects
    identity = context.character.id
    explain(
        SOURCE,
        'skill_hit',
        owner_id=identity,
        duration=BUFF_DURATION,
        cooldown=TRIGGER_INTERVAL
    )
    effects.applied_effects = [
        AppliedEffect(
            origin=effect_origin(SOURCE, 'skill_hit', context.character.id),
            effect_id='tenacity',
            source_id=identity,
            target='member',
            target_index=i,
            duration=BUFF_DURATION,
            exclusive_group='tenacity',
            strength=ATTACK_BONUS,
            buff=collected(
                party_skill_hit_bonus(ATTACK_BONUS, SHIELD_BONUS),
                SOURCE,
                'skill_hit',
                owner_id=context.character.id
            )
        ) for i in range(len(request.party))
    ]
    effects.state_events.append(
        StateEvent(
            source_id=identity,
            key='tenacity.cooldown',
            operation='activate',
            duration=TRIGGER_INTERVAL
        )
    )
    return effects
