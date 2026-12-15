"""匣里日月：前台普攻与战技/爆发命中互相提供 6 秒独立增伤（命中时实时读取）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_SECONDS,
    KEY,
    NORMAL_BUFF_KEY,
    PASSIVE_NAME,
    SKILL_BURST_BUFF_KEY,
    SOURCE,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.skill_burst_dmg_active and not state.normal_dmg_active:
        return []
    meta, _, _, (skill_burst_bonus, normal_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.skill_burst_dmg_active:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=skill_burst_bonus,
                damage_types=['skill', 'burst'],
            ),
            SOURCE, 'skill_burst_dmg', owner_id=identity,
        ))
    if state.normal_dmg_active:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=normal_bonus,
                damage_types=['normal'],
            ),
            SOURCE, 'normal_dmg', owner_id=identity,
        ))
    return buffs


def on_weapon_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'skill_burst_dmg', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'skill_burst_dmg', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if skill.damage_type == 'normal':
        new_state = state.model_copy(update={'skill_burst_dmg_active': True})
        explain(SOURCE, 'skill_burst_dmg', owner_id=identity, duration=BUFF_SECONDS)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[StateEvent(source_id=identity, key=SKILL_BURST_BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
        )
    if skill.damage_type in ('skill', 'burst'):
        new_state = state.model_copy(update={'normal_dmg_active': True})
        explain(SOURCE, 'normal_dmg', owner_id=identity, duration=BUFF_SECONDS)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[StateEvent(source_id=identity, key=NORMAL_BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
        )
    return EquipmentEffects()


def expire_in_place(state, key):
    if key == SKILL_BURST_BUFF_KEY:
        state.skill_burst_dmg_active = False
    elif key == NORMAL_BUFF_KEY:
        state.normal_dmg_active = False
    else:
        raise ValueError(f'Unknown Solar Pearl window: {key}')


def expire_solar_pearl(request, source_id, window='skill_burst_dmg', *, explanation=None):
    """显式接口：使 6 秒增伤窗口到期；返回新请求。"""
    key = {'skill_burst_dmg': SKILL_BURST_BUFF_KEY, 'normal_dmg': NORMAL_BUFF_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Solar Pearl', explanation=explanation, window=window,
    )


class SolarPearl(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_weapon_hit(context, request, skill, result, hit_context)
