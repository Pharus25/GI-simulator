"""流月针：拾取微粒/晶球获得状态，期间普攻与重击命中追加物理伤害。"""
from enka.enums.gi import Element
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...explanation import explain
from ...types import EquipmentEffect, EquipmentEffects
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME, PROC_KEY, SOURCE


def proc_damage(weapon):
    """一次注能之针物理伤害：20%～40% 攻击力，武器技标签（不属于普攻/重击/战技/爆发）。"""
    meta, _, _, (damage_from_attack,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def trigger_proc(context, request, skill, result, hit_context):
    effects = EquipmentEffects()
    identity = context.character.id
    if skill.damage_type not in ('normal', 'charged'):
        return effects
    if not hit_context.hit:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='hit_missed')
        return effects
    actual = (result.critical if hit_context.critical else result.non_critical) if hit_context.critical is not None else result.expected
    if actual <= 0:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='zero_damage')
        return effects
    state = context.state.effect(SOURCE)
    if not state.active:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='buff_inactive')
        return effects
    _, _, _, (damage_from_attack,) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'proc', owner_id=identity, multiplier=damage_from_attack)
    effects.state_events.append(StateEvent(
        source_id=identity,
        key=PROC_KEY,
        operation='activate',
    ))
    return effects


class CrescentPike(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_proc(context, request, skill, result, hit_context)
