"""试作古华：普攻/重击命中概率物理伤害。"""
from enka.enums.gi import Element
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN, COOLDOWN_KEY, PASSIVE_NAME, PROBABILITY_PERCENT, SOURCE


def proc_damage(weapon):
    """一次粉碎物理伤害：240%～480% 攻击力，不属于普攻/重击/战技/爆发。"""
    meta, _, _, (damage_from_attack,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def trigger_proc(context, request, skill, result, hit_context):
    effects = EquipmentEffects()
    identity = context.character.id
    if skill.damage_type not in ('normal', 'charged'):
        return effects
    reason = 'holder_off_field' if context.off_field else 'hit_missed' if not hit_context.hit else None
    if reason:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason=reason)
        return effects
    _, _, _, (damage_from_attack,) = resolve_weapon_properties(context.weapon)
    inp = equipment_input(hit_context, identity, SOURCE, hit=True)
    if inp.ready is None:
        raise ValueError('Prototype Archaic requires explicit ready')
    if not inp.ready:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return effects
    if not context.weapon.always_proc and inp.proc is None:
        raise ValueError('Prototype Archaic requires an explicit probability outcome')
    if not context.weapon.always_proc and inp.proc is False:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='probability_failed')
        return effects
    explain(
        SOURCE, 'proc', owner_id=identity,
        multiplier=damage_from_attack, cooldown=COOLDOWN, probability=PROBABILITY_PERCENT / 100,
    )
    effects.state_events.append(StateEvent(
        source_id=identity,
        key=COOLDOWN_KEY,
        operation='activate',
        duration=COOLDOWN,
    ))
    return effects


class PrototypeArchaic(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_proc(context, request, skill, result, hit_context)
