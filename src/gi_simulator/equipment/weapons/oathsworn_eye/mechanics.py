"""证誓之明瞳：前台施放元素战技后，元素充能效率提升 10 秒。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_KEY, BUFF_SECONDS, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (er_bonus,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', energy_recharge=er_bonus),
        SOURCE, 'er', owner_id=context.character.id,
    )]


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'er', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(SOURCE, 'er', owner_id=identity, duration=BUFF_SECONDS)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
    )


def expire_in_place(state, key=BUFF_KEY):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Oathsworn Eye window: {key}')
    state.active = False


def expire_oathsworn_eye(request, source_id, *, explanation=None):
    """显式接口：使 10 秒元素充能效率加成窗口到期；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Oathsworn Eye', explanation=explanation,
    )


class OathswornEye(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)
