"""原木刀 / 森林王器共用被动：触发草相关反应后产生种识之叶，拾取提升元素精通。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from .definition import BUFF_DURATION, EXCLUSIVE_GROUP, ICD_DURATION, LEAF_NAME, LEAF_PICKUP_FRAMES

TRIGGERS = frozenset({
    Reaction.BURNING,
    Reaction.QUICKEN,
    Reaction.AGGRAVATE,
    Reaction.SPREAD,
    Reaction.BLOOM,
    Reaction.LUNAR_BLOOM,
    Reaction.HYPERBLOOM,
    Reaction.BURGEON,
})
ICD_KEY = 'leaf_of_consciousness.icd'
PICKUP_KEY = 'leaf_of_consciousness.pickup'


def pickup_effects(request, source_id):
    """为当前场上角色施加种识之叶的元素精通加成；显式接口与按帧适配器共用。"""
    member = next(m for m in request.party if m.character.id == source_id)
    source = f'weapon:{member.weapon.key}'
    meta, _, _, (em_bonus,) = resolve_weapon_properties(member.weapon)
    return ActionEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(source, 'leaf', source_id),
                effect_id='leafofconsciousness.leaf',
                exclusive_group=EXCLUSIVE_GROUP,
                strength=em_bonus,
                source_id=source_id,
                target='member',
                target_index=request.active_index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{LEAF_NAME}', elemental_mastery=em_bonus),
                    source,
                    'leaf',
                    owner_id=source_id,
                ),
            )
        ]
    )


def on_reaction(context, request, event):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.reaction not in TRIGGERS or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(source)
    if not state.ready:
        observe(source, 'leaf', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'ready': False})
    events = [StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_DURATION)]
    if state.delayed_pickup:
        events.append(StateEvent(source_id=identity, key=PICKUP_KEY, operation='activate', duration=LEAF_PICKUP_FRAMES / 60))
        applied = []
    else:
        applied = pickup_effects(request, identity).applied_effects
    explain(source, 'leaf', owner_id=identity, reaction=event.reaction.value, delayed=state.delayed_pickup)
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new)],
        state_events=events,
        applied_effects=applied,
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Leaf of Consciousness window: {key}')
    state.ready = True


class LeafOfConsciousness(EquipmentEffect):
    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
