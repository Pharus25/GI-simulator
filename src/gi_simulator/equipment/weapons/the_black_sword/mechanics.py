"""黑剑：普攻/重击增伤与暴击回血；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.actions import ActionEffects, HealingEffect
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import COOLDOWN, COOLDOWN_KEY, KEY, PASSIVE_NAME, SOURCE


def collect_passive_buffs(context):
    meta, _, _, (dmg_bonus, _) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(
            name=f'{meta["name"]}·{PASSIVE_NAME}',
            damage_bonus=dmg_bonus,
            damage_types=['normal', 'charged'],
        ),
        SOURCE, 'damage_bonus', owner_id=context.character.id,
    )]


def heal_effect(weapon):
    """一次暴击回复：按装备者攻击力回复装备者自身生命值。"""
    meta, _, _, (_, healing_pct) = resolve_weapon_properties(weapon)
    name = f'{meta["name"]}·{PASSIVE_NAME}'
    return ActionEffects(healings=[HealingEffect(
        scaling_owner='caster',
        target='caster',
        healing=Healing(name=name, scaling_stat=ScalingStat.ATTACK, multiplier=healing_pct),
    )])


def trigger_crit_heal(context, request, skill, result, hit_context):
    identity = context.character.id
    if not hit_context.hit or skill.damage_type not in ('normal', 'charged'):
        return EquipmentEffects()
    if context.off_field:
        explain(SOURCE, 'heal', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects()
    if not hit_context.critical:
        explain(SOURCE, 'heal', owner_id=identity, triggered=False, reason='not_critical')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    if not state.ready:
        explain(SOURCE, 'heal', owner_id=identity, triggered=False, reason='cooldown')
        return EquipmentEffects()
    _, _, _, (_, healing_pct) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'heal', owner_id=identity, healing_from_attack=healing_pct, cooldown=COOLDOWN)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'ready': False}))],
        state_events=[StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='activate', duration=COOLDOWN)],
    )


def expire_in_place(state, key):
    if key != COOLDOWN_KEY:
        raise ValueError(f'Unknown The Black Sword window: {key}')
    state.ready = True


def expire_the_black_sword(request, source_id, *, explanation=None):
    """显式接口：5 秒冷却结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, COOLDOWN_KEY),
        label='The Black Sword', explanation=explanation, window='cooldown',
    )


class TheBlackSword(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_crit_heal(context, request, skill, result, hit_context)
