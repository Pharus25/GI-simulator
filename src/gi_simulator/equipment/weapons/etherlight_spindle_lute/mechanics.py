"""天光的纺琴：在场施放元素战技后 20 秒内提升元素精通。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_KEY, BUFF_SECONDS, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (em_bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=em_bonus),
        SOURCE, 'em', owner_id=context.character.id,
    )]


def on_skill_cast(context, request):
    if context.off_field or cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'em', owner_id=identity, duration=BUFF_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
    )


def expire_in_place(state, key=BUFF_KEY):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Etherlight Spindle Lute window: {key}')
    state.active = False


def expire_etherlight_spindle_lute(request, source_id, *, explanation=None):
    """显式接口：20 秒元素精通增益到期；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Etherlight Spindle Lute', explanation=explanation, window=BUFF_KEY,
    )


class EtherlightSpindleLute(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)
