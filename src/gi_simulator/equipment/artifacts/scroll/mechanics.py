"""夜魂迸发回能与反应增伤分别判定；仅返回效果描述。"""
from gi_simulator.models import AppliedEffect
from gi_simulator.models.events import ReactionEvent, NightsoulBurstEvent, EnergyEvent
from ...types import EquipmentEffects
from ...explanation import explain, collected, effect_origin
from .definition import (
    SOURCE,
    KEY,
    BURST_ENERGY,
    REACTION_BONUS,
    REACTION_DURATION,
    NIGHTSOUL_BONUS,
    NIGHTSOUL_DURATION,
)
from .buffs import reaction_element_bonus


def restore_nightsoul_energy(context, request, event):
    effects = EquipmentEffects()
    if not isinstance(event, NightsoulBurstEvent):
        explain(
            SOURCE,
            'nightsoul_energy',
            owner_id=context.character.id,
            triggered=False,
            reason='not_nightsoul_burst'
        )
        return effects
    identity = context.character.id
    explain(SOURCE, 'nightsoul_energy', owner_id=identity, energy=BURST_ENERGY)
    effects.energy_events.append(
        EnergyEvent(
            kind='direct_energy',
            source_id=identity,
            target_id=identity,
            amount=BURST_ENERGY,
            reason='烬城勇者绘卷二件套'
        )
    )
    return effects


def grant_reaction_bonuses(context, request, event):
    effects = EquipmentEffects()
    identity = context.character.id
    reason = None
    if not isinstance(event, ReactionEvent):
        reason = 'not_reaction_event'
    elif event.ongoing:
        # gcsim 只在燃烧开始时发出 OnBurning；燃烧进行中的再次附着不触发。
        reason = 'burning_already_active'
    elif event.reaction.value == 'shatter':
        reason = 'shatter_has_no_elemental_participation'
    elif event.source_id != identity:
        reason = 'reaction_not_from_holder'
    elif context.artifacts.sets[KEY] < 4:
        reason = 'requires_four_pieces'
    elif context.character.element not in event.elements:
        reason = 'reaction_missing_holder_element'
    if reason:
        explain(SOURCE, 'reaction_bonus', owner_id=identity, triggered=False, reason=reason)
        return effects
    tiers = [(REACTION_BONUS, REACTION_DURATION)]
    if event.nightsoul_blessing:
        tiers.append((NIGHTSOUL_BONUS, NIGHTSOUL_DURATION))
    explain(
        SOURCE,
        'reaction_bonus',
        owner_id=identity,
        elements=[element.name for element in event.elements],
        tiers=tiers
    )
    for bonus, duration in tiers:
        for element in event.elements:
            group = f'scroll.{bonus}.{element.name.lower()}'
            for index in range(len(request.party)):
                buff = collected(
                    reaction_element_bonus(element, bonus),
                    SOURCE,
                    'reaction_bonus',
                    owner_id=identity
                )
                effects.applied_effects.append(
                    AppliedEffect(
                        origin=effect_origin(SOURCE, 'reaction_bonus', context.character.id),
                        effect_id=group,
                        source_id=identity,
                        target='member',
                        target_index=index,
                        duration=duration,
                        exclusive_group=group,
                        strength=bonus,
                        buff=buff
                    )
                )
    return effects


def resolve_set_event(context, request, event):
    effects = restore_nightsoul_energy(context, request, event)
    effects.extend(grant_reaction_bonuses(context, request, event))
    return effects
