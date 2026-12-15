"""雪葬的星银：普攻/重击命中概率物理伤害，冰影响下提高倍率。"""
from enka.enums.gi import Element
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain, observe
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN, CRYO_AURAS, PASSIVE_NAME, cooldown_key_for


def proc_damage(weapon, multiplier=None):
    """一次霜葬物理伤害，不属于普攻/重击/战技/爆发。"""
    meta, _, _, (_, base_mult, _) = resolve_weapon_properties(weapon)
    return Skill(
        name=f'{meta["name"]}·{PASSIVE_NAME}',
        multiplier=base_mult if multiplier is None else multiplier,
        element=Element.NONE,
    )


def trigger_proc(context, request, skill, result, hit_context):
    effects = EquipmentEffects()
    identity = context.character.id
    source = f'weapon:{context.weapon.key}'
    cooldown_key = cooldown_key_for(context.weapon.key)
    if skill.damage_type not in ('normal', 'charged'):
        return effects
    reason = 'holder_off_field' if context.off_field else 'hit_missed' if not hit_context.hit else None
    if reason:
        explain(source, 'proc', owner_id=identity, triggered=False, reason=reason)
        return effects
    _, _, _, (prob_percent, damage_from_attack, cryo_damage_from_attack) = resolve_weapon_properties(context.weapon)
    inp = equipment_input(hit_context, identity, source, hit=True)
    if inp.ready is None:
        raise ValueError(f'{context.weapon.key} requires explicit ready')
    if not inp.ready:
        explain(source, 'proc', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return effects
    if prob_percent < 100 and not context.weapon.always_proc and inp.proc is None:
        raise ValueError(f'{context.weapon.key} requires an explicit probability outcome')
    if prob_percent < 100 and not context.weapon.always_proc and inp.proc is False:
        explain(source, 'proc', owner_id=identity, triggered=False, reason='probability_failed')
        return effects
    auras = hit_context.auras_after_hit
    if auras is None:
        observe(source, 'proc', owner_id=identity, reason='enemy_auras_not_provided')
        cryo_affected = False
    else:
        cryo_affected = any(aura in auras for aura in CRYO_AURAS)
    multiplier = cryo_damage_from_attack if cryo_affected else damage_from_attack
    explain(
        source, 'proc', owner_id=identity,
        multiplier=multiplier, cryo_affected=cryo_affected, cooldown=COOLDOWN, probability=prob_percent / 100,
    )
    effects.state_events.append(StateEvent(
        source_id=identity,
        key=cooldown_key,
        operation='activate',
        duration=COOLDOWN,
        amount=multiplier,
    ))
    return effects


class SnowtombedStarsilver(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_proc(context, request, skill, result, hit_context)
