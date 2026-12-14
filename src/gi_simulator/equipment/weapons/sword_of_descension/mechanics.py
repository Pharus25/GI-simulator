"""降临之剑：旅行者固定攻击力加成与普攻/重击命中概率物理伤害。"""
from enka.enums.gi import Element
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Buff, Skill
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import collected, explain, observe
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN, COOLDOWN_KEY, PASSIVE_NAME, SOURCE, TRAVELER_IDS


def is_traveler(character):
    return character.id in TRAVELER_IDS


def collect_passive_buffs(context):
    identity = context.character.id
    if not is_traveler(context.character):
        observe(SOURCE, 'traveler_attack', owner_id=identity, reason='not_traveler')
        return []
    meta, _, _, (_, _, flat_attack) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', flat_attack=flat_attack),
        SOURCE, 'traveler_attack', owner_id=identity,
    )]


def descension_proc_damage(weapon):
    """一次降世物理伤害：200% 攻击力，不属于普攻/重击/战技/爆发。"""
    meta, _, _, (_, damage_from_attack, _) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def trigger_descension_proc(context, request, skill, result, hit_context):
    effects = EquipmentEffects()
    identity = context.character.id
    if skill.damage_type not in ('normal', 'charged'):
        return effects
    reason = 'holder_off_field' if context.off_field else 'hit_missed' if not hit_context.hit else None
    if reason:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason=reason)
        return effects
    _, _, _, (prob_percent, damage_from_attack, _) = resolve_weapon_properties(context.weapon)
    inp = equipment_input(hit_context, identity, SOURCE, hit=True)
    if inp.ready is None:
        raise ValueError('Sword of Descension requires explicit ready')
    if not inp.ready:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return effects
    if not context.weapon.always_proc and inp.proc is None:
        raise ValueError('Sword of Descension requires an explicit probability outcome')
    if not context.weapon.always_proc and inp.proc is False:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='probability_failed')
        return effects
    explain(
        SOURCE, 'proc', owner_id=identity,
        multiplier=damage_from_attack, cooldown=COOLDOWN, probability=prob_percent / 100,
    )
    effects.state_events.append(StateEvent(
        source_id=identity,
        key=COOLDOWN_KEY,
        operation='activate',
        duration=COOLDOWN,
    ))
    return effects


class SwordOfDescension(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_descension_proc(context, request, skill, result, hit_context)
