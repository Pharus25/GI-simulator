"""嘟嘟可故事集：前台普攻命中提升重击伤害、重击命中提升攻击力，各持续 6 秒。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ATK_BUFF_KEY,
    BUFF_SECONDS,
    CHARGED_BUFF_KEY,
    KEY,
    PASSIVE_NAME,
    SOURCE,
)


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.charged_dmg_active and not state.atk_active:
        return []
    meta, _, _, (charged_bonus, atk_bonus) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    buffs = []
    if state.charged_dmg_active:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                damage_bonus=charged_bonus,
                damage_types=['charged'],
            ),
            SOURCE, 'charged_dmg', owner_id=identity,
        ))
    if state.atk_active:
        buffs.append(collected(
            Buff(
                name=f'{meta["name"]}·{PASSIVE_NAME}',
                attack_percent=atk_bonus,
            ),
            SOURCE, 'attack', owner_id=identity,
        ))
    return buffs


def on_weapon_hit(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'charged_dmg', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'charged_dmg', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if skill.damage_type == 'normal':
        new_state = state.model_copy(update={'charged_dmg_active': True})
        explain(SOURCE, 'charged_dmg', owner_id=identity, duration=BUFF_SECONDS)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[StateEvent(source_id=identity, key=CHARGED_BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
        )
    if skill.damage_type == 'charged':
        new_state = state.model_copy(update={'atk_active': True})
        explain(SOURCE, 'attack', owner_id=identity, duration=BUFF_SECONDS)
        return EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[StateEvent(source_id=identity, key=ATK_BUFF_KEY, operation='refresh', duration=BUFF_SECONDS)],
        )
    return EquipmentEffects()


def expire_in_place(state, key):
    if key == CHARGED_BUFF_KEY:
        state.charged_dmg_active = False
    elif key == ATK_BUFF_KEY:
        state.atk_active = False
    else:
        raise ValueError(f'Unknown Dodoco Tales window: {key}')


def expire_dodoco_tales(request, source_id, window='charged_dmg', *, explanation=None):
    """显式接口：使 6 秒增益窗口到期；返回新请求。"""
    key = {'charged_dmg': CHARGED_BUFF_KEY, 'attack': ATK_BUFF_KEY}.get(window, window)
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Dodoco Tales', explanation=explanation, window=window,
    )


class DodocoTales(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return on_weapon_hit(context, request, skill, result, hit_context)
