"""薙草之稻光：充能换算攻击力与爆发后充能；返回描述，不修改调用方状态。

换算的来源充能包括爆发后的充能提升（gcsim 同样计入非换算属性）。
"""
from gi_simulator.models import Buff
from gi_simulator.models.buffs import StatConversion
from gi_simulator.models.events import StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from .definition import SOURCE, BURST_DURATION

WINDOW_KEY = 'engulfing.burst'


def collect_passive_buffs(context):
    meta, _, _, (ratio, cap, er) = resolve_weapon_properties(context.weapon)
    owner = context.character.id
    buffs = [collected(Buff(name=meta['name'], conversions=[StatConversion(
        source='energy_recharge', target='attack_percent', ratio=ratio / 100, cap=cap / 100, threshold=1)]),
        SOURCE, 'attack', owner_id=owner)]
    if context.state.effect(SOURCE).active:
        buffs.append(collected(Buff(name=f'{meta["name"]}·充能', energy_recharge=er), SOURCE, 'burst', owner_id=owner))
    return buffs


def open_window(context, request):
    identity = context.character.id
    if cast_kind(request) != 'burst' or request.followup is not None:
        return EquipmentEffects()
    explain(SOURCE, 'burst', owner_id=identity, duration=BURST_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, context.state.effect(SOURCE).model_copy(update={'active': True}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=BURST_DURATION)])


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Engulfing Lightning window: {key}')
    state.active = False


class EngulfingLightning(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return open_window(context, request)
