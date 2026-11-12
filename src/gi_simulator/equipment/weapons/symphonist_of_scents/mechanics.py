"""Constant attack, reserve attack, and healing target deduplication rules."""
from gi_simulator.models import AppliedEffect
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import SOURCE, HEALING_BUFF_DURATION
from .buffs import passive_attack_bonus, sweet_echo_bonus


def collect_passive_buffs(context):
    attack_bonus, reserve_attack_bonus, healing_attack_bonus = resolve_weapon_properties(context.weapon)[3]
    return [
        collected(
            passive_attack_bonus(attack_bonus, reserve_attack_bonus, context.off_field),
            SOURCE,
            'passive_attack',
            owner_id=context.character.id
        )
    ]


def grant_healing_echo(context, request, healings):
    if not healings:
        explain(
            SOURCE,
            'healing_echo',
            owner_id=context.character.id,
            triggered=False,
            reason='no_healing'
        )
        return EquipmentEffects()
    attack_bonus, reserve_attack_bonus, healing_attack_bonus = resolve_weapon_properties(context.weapon)[3]
    targets = {request.caster_index, *(healing.target_index for healing in healings)}
    explain(
        SOURCE,
        'healing_echo',
        owner_id=context.character.id,
        target_indices=sorted(targets),
        duration=HEALING_BUFF_DURATION
    )
    return EquipmentEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'healing_echo', context.character.id),
                effect_id='symphonistofscents.sweet_echo',
                source_id=context.character.id,
                target='member',
                target_index=index,
                duration=HEALING_BUFF_DURATION,
                buff=collected(
                    sweet_echo_bonus(healing_attack_bonus),
                    SOURCE,
                    'healing_echo',
                    owner_id=context.character.id
                )
            ) for index in sorted(targets)
        ]
    )
