"""天空之傲：常驻全伤害提升，施放元素爆发后普攻/重击触发真空刃物理伤害（按帧战斗见 battle.py）。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, BLADE_NAME, BUFF_DURATION, MAX_BLADES, WINDOW_KEY


def collect_passive_buffs(context):
    meta, _, _, (damage_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], damage_bonus=damage_bonus), SOURCE, 'damage',
                      owner_id=context.character.id)]


def open_window(context, request):
    identity = context.character.id
    if (cast_kind(request) != 'burst' or request.followup is not None
            or request.party[request.active_index].character.id != identity):
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'window', owner_id=identity, duration=BUFF_DURATION, blades=MAX_BLADES)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={
            'window': True, 'blades_left': MAX_BLADES,
        }))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=BUFF_DURATION)],
    )


def vacuum_blade_damage(weapon):
    """一次真空刃伤害：攻击力比例的物理伤害，不属于普攻或重击。"""
    meta, _, _, (_, ratio) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{BLADE_NAME}', multiplier=ratio, element=Element.NONE)


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Skyward Pride window: {key}')
    state.window = False
    state.blades_left = 0


def expire_skyward_pride(request, source_id, window='window', *, explanation=None):
    """显式接口：二十秒真空刃窗口结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, WINDOW_KEY),
                               label='Skyward Pride', explanation=explanation, window=window)


class SkywardPride(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)
