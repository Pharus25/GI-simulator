"""「一心传」名刀：常驻增伤降低 50%，前台普攻/重击/下落命中触发物理伤害与（除 -01 外）治疗。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff, Skill
from gi_simulator.models.actions import ActionEffects, HealingEffect
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.events import StateEvent
from gi_simulator.models.healing import Healing
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import (
    DMG_PENALTY,
    HEAL_ATK_RATIO,
    HEAL_KEYS,
    ICD_KEY,
    INTERVAL,
    KEY,
    PASSIVE_NAME,
    PROC_ATK_RATIO,
    PROC_KEY,
)

TRIGGER_DAMAGE_TYPES = ('normal', 'charged', 'plunge')


def collect_passive_buffs(context):
    source = f'weapon:{context.weapon.key}'
    meta = resolve_weapon_properties(context.weapon)[0]
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', damage_bonus=DMG_PENALTY),
        source, 'penalty', owner_id=context.character.id,
    )]


def cursed_spirit_damage(weapon):
    """祟灵触发的一次物理伤害：攻击力倍率，不属于普攻、重击或下落。"""
    meta = resolve_weapon_properties(weapon)[0]
    return Skill(name=f'{meta["name"]}·祟灵', multiplier=PROC_ATK_RATIO, element=Element.NONE)


def heal_effect(weapon):
    """触发祟灵时的生命值恢复：按装备者攻击力回复装备者自身生命值。"""
    meta = resolve_weapon_properties(weapon)[0]
    name = f'{meta["name"]}·{PASSIVE_NAME}'
    return ActionEffects(healings=[HealingEffect(
        scaling_owner='caster',
        target='caster',
        healing=Healing(name=name, scaling_stat=ScalingStat.ATTACK, multiplier=HEAL_ATK_RATIO),
    )])


def trigger_cursed_spirit(context, request, skill, result, hit_context):
    key = context.weapon.key
    source = f'weapon:{key}'
    identity = context.character.id
    if context.off_field:
        observe(source, 'proc', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    if not hit_context.hit:
        observe(source, 'proc', owner_id=identity, reason='hit_missed')
        return EquipmentEffects()
    if skill.damage_type not in TRIGGER_DAMAGE_TYPES:
        observe(source, 'proc', owner_id=identity, reason='damage_type_mismatch')
        return EquipmentEffects()
    state = context.state.effect(source)
    if not state.ready:
        observe(source, 'proc', owner_id=identity, reason='icd_not_ready')
        return EquipmentEffects()
    new_state = state.model_copy(update={'ready': False})
    has_heal = key in HEAL_KEYS
    explain(
        source, 'proc', owner_id=identity,
        multiplier=PROC_ATK_RATIO,
        healing_from_attack=HEAL_ATK_RATIO if has_heal else 0.0,
        cooldown=INTERVAL,
    )
    return EquipmentEffects(
        state_changes=[StateChange(identity, source, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL),
            StateEvent(source_id=identity, key=PROC_KEY, operation='activate'),
        ],
    )


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f'Unknown Prized Isshin Blade window: {key}')
    state.ready = True


def expire_prized_isshin_blade(request, source_id, *, key=KEY, explanation=None):
    """显式接口：8 秒限频结束；返回新请求。"""
    return update_holder_state(
        request, source_id, f'weapon:{key}', key, lambda s: expire_in_place(s, ICD_KEY),
        label='Prized Isshin Blade', explanation=explanation, window='icd',
    )


class PrizedIsshinBlade(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_cursed_spirit(context, request, skill, result, hit_context)
