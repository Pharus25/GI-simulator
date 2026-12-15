"""霜雪誓约：在场施放元素战技提升元素精通，持续 12 秒。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, EM_KEY, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (em_bonus,) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', elemental_mastery=em_bonus),
        SOURCE, 'skill_em', owner_id=identity,
    )]


def on_skill_cast(context, request):
    if context.off_field or cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'skill_em', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=EM_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == EM_KEY:
        state.active = False
    else:
        raise ValueError(f'Unknown Covenant of Frost and Snow window: {key}')


def expire_covenant_of_frost_and_snow(request, source_id, *, explanation=None):
    """显式接口：12 秒元素精通窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, EM_KEY),
        label='Covenant of Frost and Snow', explanation=explanation,
    )


class CovenantOfFrostAndSnow(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)
