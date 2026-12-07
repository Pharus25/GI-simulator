"""碧落之珑：施放爆发或创造护盾触发「定土玉圭」，生命值转对应元素伤害加成与回能效果。"""
from gi_simulator.models import Buff
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.buffs import StatConversion
from gi_simulator.models.events import EnergyEvent, ShieldEvent, StateEvent
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import KEY, PASSIVE_NAME, SOURCE, WINDOW_DURATION, WINDOW_KEY


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (_, per_1000_hp, max_dmg) = resolve_weapon_properties(context.weapon)
    # 选用 StatConversion 而不是在命中时读取：
    # 1) gcsim 使用 StatMod（按 MaxHP() 写入面板），可被锁面板快照冻结；
    # 2) StatConversion 在引擎面板结算后统一换算，显式接口与按帧战斗共享同一口径，不会产生递归。
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            conversions=[StatConversion(
                source='hp',
                target='elemental_damage_bonus',
                ratio=per_1000_hp / 100.0 / 1000.0,
                cap=max_dmg / 100.0,
                element=context.character.element,
            )],
        ),
        SOURCE,
        'elemental_damage',
        owner_id=context.character.id,
    )]


def _activate(context, reason_tag):
    identity = context.character.id
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(SOURCE, reason_tag, owner_id=identity, duration=WINDOW_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION)],
    )


def activate_on_burst(context, request):
    if cast_kind(request) != 'burst' or request.followup is not None:
        return EquipmentEffects()
    return _activate(context, 'burst')


def activate_on_shield(context, request, event):
    identity = context.character.id
    if not isinstance(event, ShieldEvent) or event.source_id != identity:
        return EquipmentEffects()
    return _activate(context, 'shield')


def energy_tick_effects(weapon, owner_id):
    """一次「定土玉圭」回能：返回含 EnergyEvent 的 ActionEffects（显式接口亦可复用）。"""
    meta, _, _, (energy, _, _) = resolve_weapon_properties(weapon)
    return ActionEffects(
        energy_events=[EnergyEvent(
            kind='direct_energy',
            source_id=owner_id,
            target_id=owner_id,
            amount=energy,
            reason=meta['name'],
        )]
    )


def expire_in_place(state, window_key):
    if window_key != WINDOW_KEY:
        raise ValueError(f"Unknown Jadefall's Splendor window: {window_key}")
    state.active = False


def expire_jadefalls_splendor(request, source_id, window='window', *, explanation=None):
    """显式接口：「定土玉圭」3 秒结束；返回新请求。"""
    window_key = {'window': WINDOW_KEY}.get(window, window)
    return update_holder_state(
        request,
        source_id,
        SOURCE,
        KEY,
        lambda s: expire_in_place(s, window_key),
        label="Jadefall's Splendor",
        explanation=explanation,
        window=window,
    )


class JadefallsSplendor(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return activate_on_burst(context, request)

    def on_event(self, context, request, event):
        return activate_on_shield(context, request, event)
