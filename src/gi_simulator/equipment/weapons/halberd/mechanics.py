"""钺矛：普通攻击命中后触发额外物理伤害（无概率、无在场检查、10 秒冷却）。"""
from enka.enums.gi import Element
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models import Skill
from gi_simulator.models.events import StateEvent
from ...explanation import explain
from ...types import EquipmentEffect, EquipmentEffects
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN, COOLDOWN_KEY, PASSIVE_NAME, SOURCE


def proc_damage(weapon):
    """一次沉重物理伤害：160%～320% 攻击力，damage_type 为空（不自我触发）。"""
    meta, _, _, (damage_from_attack,) = resolve_weapon_properties(weapon)
    return Skill(name=f'{meta["name"]}·{PASSIVE_NAME}', multiplier=damage_from_attack, element=Element.NONE)


def trigger_proc(context, request, skill, result, hit_context):
    effects = EquipmentEffects()
    identity = context.character.id
    if skill.damage_type != 'normal':
        return effects
    if not hit_context.hit:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='hit_missed')
        return effects
    # 与 gcsim halberd.go 一致：仅检查 ActorIndex 与 AttackTagNormal，不检查在场状态。
    inp = equipment_input(hit_context, identity, SOURCE, hit=True)
    if inp.ready is None:
        raise ValueError('Halberd requires explicit ready')
    if not inp.ready:
        explain(SOURCE, 'proc', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return effects
    _, _, _, (damage_from_attack,) = resolve_weapon_properties(context.weapon)
    explain(SOURCE, 'proc', owner_id=identity, multiplier=damage_from_attack, cooldown=COOLDOWN)
    effects.state_events.append(StateEvent(
        source_id=identity,
        key=COOLDOWN_KEY,
        operation='activate',
        duration=COOLDOWN,
    ))
    return effects


class Halberd(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_proc(context, request, skill, result, hit_context)
