"""天空之刃：暴击率、施放爆发后的破空之势；额外伤害只在按帧战斗中作为独立命中（见 battle.py）。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, BUFF_NAME, BUFF_DURATION, WINDOW_KEY


def collect_passive_buffs(context):
    meta, _, _, (crit, _, _, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], crit_rate=crit), SOURCE, 'crit', owner_id=context.character.id)]


def open_window(context, request):
    identity = context.character.id
    if (cast_kind(request) != 'burst' or request.followup is not None
            or request.party[request.active_index].character.id != identity):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'window', owner_id=identity, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'window': True}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=BUFF_DURATION)])


def extra_damage(weapon):
    """破空之势的一次额外伤害：攻击力比例的物理伤害，不属于普攻或重击。"""
    meta, _, _, (_, _, _, ratio) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{BUFF_NAME}', multiplier=ratio, element=Element.NONE)


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Skyward Blade window: {key}')
    state.window = False


def expire_skyward_blade(request, source_id, window='window', *, explanation=None):
    """显式接口：破空之势结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, WINDOW_KEY),
                               label='Skyward Blade', explanation=explanation, window=window)


class SkywardBlade(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)
