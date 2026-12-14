"""笼钓瓶一心：前台普攻、重击或下落攻击命中触发攻击力提升与物理范围伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    ATK_PERCENT_BONUS,
    BUFF_KEY,
    DURATION,
    ICD_KEY,
    INTERVAL,
    KEY,
    PASSIVE_NAME,
    PROC_ATK_RATIO,
    PROC_KEY,
    SOURCE,
)

TRIGGER_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def collect_passive_buffs(context):
    if not context.state.effect(SOURCE).active:
        return []
    meta = resolve_weapon_properties(context.weapon)[0]
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=ATK_PERCENT_BONUS),
        SOURCE, 'attack', owner_id=context.character.id,
    )]


def hewing_gale_damage(weapon):
    """切落风触发的一次物理伤害：攻击力倍率，不属于普攻、重击或下落。"""
    meta = resolve_weapon_properties(weapon)[0]
    return Skill(name=f'{meta["name"]}·切落风', multiplier=PROC_ATK_RATIO, element=Element.NONE)


def trigger_hewing_gale(context, request, skill, result, hit_context):
    identity = context.character.id
    if context.off_field:
        observe(SOURCE, 'attack', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(SOURCE, 'attack', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type not in TRIGGER_DAMAGE_TYPES:
        observe(SOURCE, 'attack', owner_id=identity, reason='damage_type_mismatch')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'attack', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'active': True, 'ready': False})
    explain(SOURCE, 'attack', owner_id=identity, attack_percent=ATK_PERCENT_BONUS, duration=DURATION)
    explain(SOURCE, 'damage', owner_id=identity, multiplier=PROC_ATK_RATIO)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=DURATION),
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL),
            StateEvent(source_id=identity, key=PROC_KEY, operation='activate'),
        ],
    )


def expire_in_place(state, key):
    if key == BUFF_KEY:
        state.active = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Kagotsurube Isshin window: {key}')


def expire_kagotsurube_isshin(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'buff'（8 秒攻击力加成结束）或 'icd'（8 秒限频结束）；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Kagotsurube Isshin', explanation=explanation, window=window,
    )


class KagotsurubeIsshin(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_hewing_gale(context, request, skill, result, hit_context)
