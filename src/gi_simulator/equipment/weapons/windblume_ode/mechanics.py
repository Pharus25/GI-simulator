"""风花之颂：前台施放元素战技后提升攻击力，持续 6 秒，再次施放刷新。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (attack_percent,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=attack_percent),
        SOURCE, 'skill_atk', owner_id=context.character.id,
    )]


def on_skill_cast(context, request):
    identity = context.character.id
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    if context.off_field:
        observe(SOURCE, 'skill_atk', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    _, _, _, (attack_percent,) = resolve_weapon_properties(context.weapon)
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'skill_atk', owner_id=identity, attack_percent=attack_percent, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
    else:
        raise ValueError(f'Unknown Windblume Ode window: {key}')


def expire_windblume_ode(request, source_id, *, explanation=None):
    """显式接口：6 秒攻击力加成结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Windblume Ode', explanation=explanation,
    )


class WindblumeOde(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_skill_cast(context, request)
