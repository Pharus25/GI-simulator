"""幽夜华尔兹：前台普攻/战技命中互相提供 5 秒独立增伤（命中时实时读取）。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    BUFF_DURATION,
    ICD_KEY,
    ICD_SECONDS,
    KEY,
    NORMAL_BUFF_KEY,
    PASSIVE_NAME,
    SKILL_BUFF_KEY,
    SOURCE,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.skill_dmg_active and not state.normal_dmg_active:
        return []
    meta, _, _, (skill_dmg_bonus, normal_dmg_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.skill_dmg_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=skill_dmg_bonus, damage_types=['skill']),
            SOURCE, 'skill_dmg', owner_id=identity,
        ))
    if state.normal_dmg_active:
        buffs.append(collected(
            Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=normal_dmg_bonus, damage_types=['normal']),
            SOURCE, 'normal_dmg', owner_id=identity,
        ))
    return buffs


def on_weapon_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'skill_dmg', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'skill_dmg', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'skill_dmg', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()

    # gcsim 先设 buffIcd 再判断攻击标签：同帧先命中的爆发等其他伤害也会占用这一次处理。
    update = {'ready': False}
    state_events = [StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=ICD_SECONDS)]
    if skill.damage_type == 'normal':
        update['skill_dmg_active'] = True
        state_events.append(StateEvent(source_id=identity, key=SKILL_BUFF_KEY, operation='refresh', duration=BUFF_DURATION))
        explain(SOURCE, 'skill_dmg', owner_id=identity, duration=BUFF_DURATION)
    elif skill.damage_type == 'skill':
        update['normal_dmg_active'] = True
        state_events.append(StateEvent(source_id=identity, key=NORMAL_BUFF_KEY, operation='refresh', duration=BUFF_DURATION))
        explain(SOURCE, 'normal_dmg', owner_id=identity, duration=BUFF_DURATION)

    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update=update))],
        state_events=state_events,
    )


def expire_in_place(state, key):
    if key == SKILL_BUFF_KEY:
        state.skill_dmg_active = False
    elif key == NORMAL_BUFF_KEY:
        state.normal_dmg_active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Mitternachtswaltz window: {key}')


def expire_mitternachtswaltz(request, source_id, window='skill_dmg', *, explanation=None):
    """显式接口：5 秒增伤窗口或 2 帧限频结束；返回新请求。"""
    key = {'skill_dmg': SKILL_BUFF_KEY, 'normal_dmg': NORMAL_BUFF_KEY, 'icd': ICD_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Mitternachtswaltz', explanation=explanation, window=window,
    )


class Mitternachtswaltz(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_weapon_hit(context, request, skill, result, hit_context)
