"""衔珠海皇：常驻元素爆发增伤，元素爆发命中后召唤大鲔冲击物理范围伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import COOLDOWN, COOLDOWN_KEY, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (burst_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            damage_bonus=burst_bonus,
            damage_types=['burst'],
        ),
        SOURCE, 'burst_damage', owner_id=context.character.id,
    )]


def proc_damage(weapon):
    """一次大鲔冲击物理伤害：100%～200% 攻击力，武器技标签（不吃元素爆发增伤）。"""
    meta, _, _, (_, damage_from_attack) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def trigger_proc(context, request, skill, result, hit_context):
    effects = EquipmentEffects()
    identity = context.character.id
    if skill.damage_type != 'burst':
        return effects
    reason = 'holder_off_field' if context.off_field else 'hit_missed' if not hit_context.hit else None
    if reason:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason=reason)
        return effects
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return effects
    _, _, _, (_, damage_from_attack) = resolve_weapon_properties(context.weapon)
    new_state = state.model_copy(update={'ready': False})
    explain(SOURCE, 'proc', owner_id=identity, multiplier=damage_from_attack, cooldown=COOLDOWN)
    effects.state_changes.append(StateChange(identity, SOURCE, new_state))
    effects.state_events.append(StateEvent(
        source_id=identity,
        key=COOLDOWN_KEY,
        operation='activate',
        duration=COOLDOWN,
    ))
    return effects


def expire_in_place(state, key):
    if key != COOLDOWN_KEY:
        raise ValueError(f'Unknown Luxurious Sea-Lord window: {key}')
    state.ready = True


def expire_luxurious_sea_lord(request, source_id, *, explanation=None):
    """显式接口：15 秒限频结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, COOLDOWN_KEY),
        label='Luxurious Sea-Lord', explanation=explanation, window='cooldown',
    )


class LuxuriousSeaLord(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_proc(context, request, skill, result, hit_context)
