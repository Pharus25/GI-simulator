"""贯月矢：触发草相关反应后产生苏生之叶，拾取提升攻击力（12 秒，20 秒限频，后台可触发）。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, EXCLUSIVE_GROUP, ICD_DURATION, KEY, LEAF_NAME, LEAF_PICKUP_FRAMES, SOURCE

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
ICD_KEY = 'moonpiercer.icd'
PICKUP_KEY = 'moonpiercer.pickup'


def pickup_effects(request, source_id):
    """为当前场上角色施加苏生之叶的攻击力加成；显式接口与按帧适配器共用。"""
    member = next(m for m in request.party if m.character.id == source_id)
    meta, _, _, (atk_bonus,) = resolve_weapon_properties(member.weapon)
    return ActionEffects(
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'leaf', source_id),
                effect_id='moonpiercer.leaf',
                exclusive_group=EXCLUSIVE_GROUP,
                strength=atk_bonus,
                source_id=source_id,
                target='member',
                target_index=request.active_index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(name=f'{meta["name"]}·{LEAF_NAME}', attack_percent=atk_bonus),
                    SOURCE,
                    'leaf',
                    owner_id=source_id,
                ),
            )
        ]
    )


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.reaction not in TRIGGERS or event.source_id != identity:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'leaf', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new = state.model_copy(update={'ready': False})
    events = [StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_DURATION)]
    if state.delayed_pickup:
        events.append(StateEvent(source_id=identity, key=PICKUP_KEY, operation='activate', duration=LEAF_PICKUP_FRAMES / 60))
        applied = []
    else:
        applied = pickup_effects(request, identity).applied_effects
    explain(SOURCE, 'leaf', owner_id=identity, reaction=event.reaction.value, delayed=state.delayed_pickup)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=events,
        applied_effects=applied,
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Moonpiercer window: {key}')
    state.ready = True


def expire_moonpiercer(request, source_id, *, explanation=None):
    """显式接口：20 秒限频结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, ICD_KEY),
        label='Moonpiercer', explanation=explanation, window='icd',
    )


class Moonpiercer(EquipmentEffect):
    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
