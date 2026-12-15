"""风信之锋：在场触发元素反应后 10 秒内提升攻击力与元素精通。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import ReactionEvent, StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, KEY, PASSIVE_NAME, REQUIRE_ON_FIELD, SOURCE, WINDOW_KEY


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (atk_percent, em_bonus) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            attack_percent=atk_percent,
            elemental_mastery=em_bonus,
        ),
        SOURCE, 'reaction_boost', owner_id=context.character.id,
    )]


def on_reaction(context, request, event):
    identity = context.character.id
    if not isinstance(event, ReactionEvent) or event.ongoing or event.source_id != identity:
        return EquipmentEffects()
    if REQUIRE_ON_FIELD and context.off_field:
        observe(
            SOURCE, 'reaction_boost', owner_id=identity,
            reason='holder_off_field', reaction=event.reaction.value,
        )
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(
        SOURCE, 'reaction_boost', owner_id=identity,
        reaction=event.reaction.value, duration=BUFF_DURATION,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(
            source_id=identity, key=WINDOW_KEY, operation='refresh', duration=BUFF_DURATION,
        )],
    )


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Missive Windspear window: {key}')
    state.active = False


def expire_missive_windspear(request, source_id, *, explanation=None):
    """显式接口：10 秒加成窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, WINDOW_KEY),
        label='Missive Windspear', explanation=explanation,
    )


class MissiveWindspear(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_event(self, context, request, event):
        return on_reaction(context, request, event)
