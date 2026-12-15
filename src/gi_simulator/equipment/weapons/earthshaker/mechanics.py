"""撼地者：队伍触发火元素相关反应后提升装备者元素战技伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE

DIRECT_PYRO_REACTIONS = frozenset({
    Reaction.OVERLOADED,
    Reaction.VAPORIZE,
    Reaction.MELT,
    Reaction.BURGEON,
})


def is_pyro_related_reaction(event):
    """是否属于 gcsim 认定的火元素相关反应（含烈绽放，不含绽放、超绽放，燃烧仅限点燃）。"""
    if not isinstance(event, ReactionEvent):
        return False
    if event.reaction in DIRECT_PYRO_REACTIONS:
        return True
    if event.reaction == Reaction.BURNING:
        return not event.ongoing
    if event.reaction in (Reaction.SWIRL, Reaction.CRYSTALLIZE):
        return Element.PYRO in event.elements
    return False


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        return []
    meta, _, _, (skill_bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            damage_bonus=skill_bonus,
            damage_types=['skill'],
        ),
        SOURCE, 'skill_damage', owner_id=context.character.id,
    )]


def trigger_on_reaction(context, request, event):
    if not is_pyro_related_reaction(event):
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(
        SOURCE, 'skill_damage', owner_id=identity,
        reaction=event.reaction.value, source_id=event.source_id, duration=BUFF_DURATION,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(
            source_id=identity,
            key=BUFF_KEY,
            operation='refresh',
            duration=BUFF_DURATION,
        )],
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Earthshaker window: {key}')
    state.active = False


def expire_earthshaker(request, source_id, *, explanation=None):
    """显式接口：8 秒持续时间结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Earthshaker', explanation=explanation, window='buff',
    )


class Earthshaker(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return trigger_on_reaction(context, request, event)
