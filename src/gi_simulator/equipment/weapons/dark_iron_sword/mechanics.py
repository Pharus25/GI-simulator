"""暗铁剑：在场触发雷相关反应后提升攻击力 12 秒。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE

TRIGGER_REACTIONS = frozenset({
    Reaction.OVERLOADED,
    Reaction.SUPERCONDUCT,
    Reaction.STELLAR_CONDUCT,
    Reaction.ELECTRO_CHARGED,
    Reaction.LUNAR_CHARGED,
    Reaction.QUICKEN,
    Reaction.AGGRAVATE,
    Reaction.HYPERBLOOM,
})


def _matches_reaction(event):
    if event.reaction in TRIGGER_REACTIONS:
        return True
    return event.reaction == Reaction.SWIRL and Element.ELECTRO in event.elements


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (atk_percent,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
        SOURCE, 'atk', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    if not _matches_reaction(event):
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'atk', owner_id=identity, triggered=False, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'atk', owner_id=identity, reaction=event.reaction.value, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
    else:
        raise ValueError(f'Unknown Dark Iron Sword window: {key}')


def expire_dark_iron_sword(request, source_id, *, explanation=None):
    """显式接口：12 秒攻击力加成窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Dark Iron Sword', explanation=explanation, window='atk',
    )


class DarkIronSword(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
