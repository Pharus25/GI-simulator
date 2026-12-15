"""测距规：受治疗或进行实际恢复量大于 0 的治疗获得团结标记；在场施放战技或爆发消耗标记提升攻击力与全元素伤害加成。"""
from gi_simulator.models import AppliedEffect, Buff
from gi_simulator.models.events import HealingResolvedEvent, StateEvent
from ...common import cast_kind
from ...explanation import collected, effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_DURATION,
    BUFF_NAME,
    ICD_DURATION,
    ICD_KEY,
    KEY,
    MAX_SYMBOLS,
    SOURCE,
    SYMBOL_DURATION,
    SYMBOL_KEY,
)


def gain_symbols(context, request, event):
    if not isinstance(event, HealingResolvedEvent):
        return EquipmentEffects()
    identity = context.character.id
    if event.health_events is not None:
        gains = sum(
            1
            for e in event.health_events
            if e.reason == 'healing' and (e.source_id == identity or e.target_id == identity) and e.effective > 0
        )
    else:
        gains = sum(
            1
            for h in event.healings
            if (event.source_id == identity or h.target_id == identity) and h.amount > 0
        )
    if gains <= 0:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_stacks = min(MAX_SYMBOLS, state.stacks + gains)
    new_state = state.model_copy(update={'stacks': new_stacks})
    explain(SOURCE, 'symbols', owner_id=identity, stacks=new_stacks, gains=gains, duration=SYMBOL_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[StateEvent(source_id=identity, key=SYMBOL_KEY, operation='refresh', duration=SYMBOL_DURATION)],
    )


def cast_handler(context, request):
    identity = context.character.id
    kind = cast_kind(request)
    if kind not in ('skill', 'burst') or request.followup is not None:
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if state.stacks <= 0:
        observe(SOURCE, 'struggle', owner_id=identity, reason='no_symbols')
        return EquipmentEffects()
    if not state.ready:
        observe(SOURCE, 'struggle', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    index = next(i for i, m in enumerate(request.party) if m.character.id == identity)
    if request.active_index != index:
        observe(SOURCE, 'struggle', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    consumed = state.stacks
    meta, _, _, (atk_per_symbol, ele_per_symbol) = resolve_weapon_properties(context.weapon)
    atk_bonus = atk_per_symbol * consumed
    ele_bonus = ele_per_symbol * consumed
    new_state = state.model_copy(update={'stacks': 0, 'ready': False})
    explain(
        SOURCE, 'struggle', owner_id=identity, consumed=consumed,
        attack_percent=atk_bonus, elemental_damage_bonus=ele_bonus,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=SYMBOL_KEY, operation='clear'),
            # gcsim AddStatus 在到期帧仍生效（Expiry() < f 才失效），冷却门槛 +1 帧对齐
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_DURATION + 0.5 / 60),
        ],
        applied_effects=[
            AppliedEffect(
                origin=effect_origin(SOURCE, 'struggle', identity),
                effect_id=f'{KEY}.struggle',
                source_id=identity,
                target='member',
                target_index=index,
                duration=BUFF_DURATION,
                buff=collected(
                    Buff(
                        name=f'{meta["name"]}·{BUFF_NAME}',
                        attack_percent=atk_bonus,
                        all_elemental_damage_bonus=ele_bonus,
                    ),
                    SOURCE,
                    'struggle',
                    owner_id=identity,
                ),
            )
        ],
    )


def expire_in_place(state, key):
    if key == SYMBOL_KEY:
        state.stacks = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Range Gauge window: {key}')


def expire_range_gauge(request, source_id, window='symbol', *, explanation=None):
    """显式接口：30 秒团结标记或 15 秒冷却结束；返回新请求。"""
    key = {'symbol': SYMBOL_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Range Gauge', explanation=explanation, window=window,
    )


class RangeGauge(EquipmentEffect):
    def on_party_healing(self, context, request, event):
        return gain_symbols(context, request, event)

    def on_cast(self, context, request):
        return cast_handler(context, request)
