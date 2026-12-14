"""桂木斩长正：元素战技增伤，元素战技命中后流失 3 点能量并在第 2/4/6 秒恢复能量（10 秒限频，后台可触发）。"""
from gi_simulator.models import Buff
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.events import EnergyEvent, StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ENERGY_DRAIN,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    PASSIVE_NAME,
    REGEN_COUNT,
    REGEN_INTERVAL_SECONDS,
    REGEN_KEY,
    SOURCE,
)


def skill_buffs(context):
    meta, _, _, (bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=bonus, damage_types=['skill']),
        SOURCE, 'skill', owner_id=context.character.id,
    )]


def regen_effects(request, source_id):
    """构造单次延迟回能效果；显式接口与按帧适配器共用。"""
    member = next(m for m in request.party if m.character.id == source_id)
    meta, _, _, (_, regen_amount) = resolve_weapon_properties(member.weapon)
    return ActionEffects(
        energy_events=[
            EnergyEvent(
                kind='direct_energy',
                source_id=source_id,
                target_id=source_id,
                amount=regen_amount,
                reason=f'{meta["name"]}·{PASSIVE_NAME}',
            )
        ]
    )


def trigger_energy_cycle(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit:
        observe(SOURCE, 'energy', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type != 'skill':
        observe(SOURCE, 'energy', owner_id=identity, reason='damage_type_mismatch')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'energy', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    meta, _, _, (_, regen_amount) = resolve_weapon_properties(context.weapon)
    new_state = state.model_copy(update={'ready': False})
    explain(SOURCE, 'energy', owner_id=identity, drain=ENERGY_DRAIN, regen=regen_amount, count=REGEN_COUNT)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        energy_events=[
            EnergyEvent(
                kind='energy_drain',
                source_id=identity,
                target_id=identity,
                amount=ENERGY_DRAIN,
                reason=f'{meta["name"]}·{PASSIVE_NAME}',
            )
        ],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS),
            StateEvent(source_id=identity, key=REGEN_KEY, operation='activate', duration=REGEN_INTERVAL_SECONDS),
        ],
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Katsuragikiri Nagamasa window: {key}')
    state.ready = True


def expire_katsuragikiri_nagamasa(request, source_id, *, explanation=None):
    """显式接口：10 秒限频结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, ICD_KEY),
        label='Katsuragikiri Nagamasa', explanation=explanation, window='icd',
    )


class KatsuragikiriNagamasa(EquipmentEffect):
    def collect_buffs(self, context):
        return skill_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_energy_cycle(context, request, skill, result, hit_context)
