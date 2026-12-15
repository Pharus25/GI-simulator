"""白辰之环：在场触发雷元素相关反应，为队伍对应元素角色提供元素伤害加成。"""
from enka.enums.gi import Element

from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from .definition import (
    BUFF_SECONDS,
    ICD_KEY_PREFIX,
    ICD_SECONDS,
    PASSIVE_NAME,
    REACTION_OTHER_ELEMENT,
    SOURCE,
)


def _reaction_other_element(event):
    if event.reaction in REACTION_OTHER_ELEMENT:
        return REACTION_OTHER_ELEMENT[event.reaction]
    if event.reaction == Reaction.SWIRL and Element.ELECTRO in event.elements:
        return Element.ANEMO
    if event.reaction == Reaction.CRYSTALLIZE and Element.ELECTRO in event.elements:
        return Element.GEO
    return None


def expire_in_place(state, element_name):
    if element_name in state.icd_elements:
        state.icd_elements = [e for e in state.icd_elements if e != element_name]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    other_element = _reaction_other_element(event)
    if other_element is None:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'reaction_bonus', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()

    meta, _, _, (bonus,) = resolve_weapon_properties(context.weapon)
    state = context.state.effect(SOURCE)
    icd_set = set(state.icd_elements)
    eligible = (Element.ELECTRO, other_element)

    applied_effects = []
    granted_elements = []
    for index, member in enumerate(request.party):
        char_ele = member.character.element
        if char_ele not in eligible:
            continue
        ele_key = char_ele.name.lower()
        if ele_key in icd_set:
            continue
        if ele_key not in granted_elements:
            granted_elements.append(ele_key)
        group = f'hakushinring.{ele_key}'
        buff = collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                elemental_damage_bonus={char_ele: bonus},
            ),
            SOURCE,
            'reaction_bonus',
            owner_id=identity,
        )
        applied_effects.append(
            AppliedEffect(
                origin=effect_origin(SOURCE, 'reaction_bonus', identity),
                effect_id=group,
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_SECONDS,
                exclusive_group=group,
                strength=bonus,
                buff=buff,
            )
        )

    if not granted_elements:
        observe(SOURCE, 'reaction_bonus', owner_id=identity, triggered=False, reason='element_on_icd_or_no_match')
        return EquipmentEffects()

    new_state = state.model_copy(update={'icd_elements': state.icd_elements + granted_elements})
    state_events = [
        StateEvent(
            source_id=identity,
            key=f'{ICD_KEY_PREFIX}{ele_key}',
            operation='activate',
            duration=ICD_SECONDS,
        )
        for ele_key in granted_elements
    ]
    explain(
        SOURCE,
        'reaction_bonus',
        owner_id=identity,
        reaction=event.reaction.value,
        elements=granted_elements,
        bonus=bonus,
        duration=BUFF_SECONDS,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        applied_effects=applied_effects,
        state_events=state_events,
    )


class HakushinRing(EquipmentEffect):
    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
