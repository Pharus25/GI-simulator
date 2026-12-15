"""飞天御剑：在场施放元素爆发后提升攻击力 15 秒（移动速度不模拟）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, BUFF_KEY, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (atk_percent,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=atk_percent),
        SOURCE, 'atk', owner_id=context.character.id,
    )]


def on_burst_cast(context, request):
    if context.off_field or cast_kind(request) != 'burst' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'atk', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
    else:
        raise ValueError(f'Unknown Skyrider Sword window: {key}')


def expire_skyrider_sword(request, source_id, *, explanation=None):
    """显式接口：15 秒攻击力加成窗口结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Skyrider Sword', explanation=explanation, window='atk',
    )


class SkyriderSword(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return on_burst_cast(context, request)
