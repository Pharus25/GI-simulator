"""祭礼剑：元素战技伤害时按概率重置战技冷却；返回描述，不修改调用方状态。"""
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models.events import StateEvent
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect, EquipmentEffects
from ...explanation import explain
from .definition import COOLDOWN_KEY, RESET_KEY


def reset_skill_cooldown(context, request, skill, result, hit_context):
    # 祭礼剑、祭礼残章等同效果武器共用本规则；来源与逐段输入按所装备的武器键区分。
    SOURCE = f'weapon:{context.weapon.key}'
    identity = context.character.id
    reason = ('holder_off_field' if context.off_field else 'not_skill_damage' if skill.damage_type != 'skill'
              else 'hit_missed' if not hit_context.hit else 'zero_damage' if not result.expected else None)
    if reason:
        explain(SOURCE, 'reset', owner_id=identity, triggered=False, reason=reason)
        return EquipmentEffects()
    probability_percent, cooldown = resolve_weapon_properties(context.weapon)[3]
    inputs = equipment_input(hit_context, identity, SOURCE, hit=True)
    if inputs.ready is None:
        raise ValueError('Sacrificial Sword requires explicit ready confirmation (cooldown gate and skill on cooldown)')
    if not inputs.ready:
        explain(SOURCE, 'reset', owner_id=identity, triggered=False, reason='not_ready')
        return EquipmentEffects()
    if probability_percent < 100 and not context.weapon.always_proc and inputs.proc is None:
        raise ValueError('Sacrificial Sword requires an explicit probability outcome')
    if inputs.proc is False:
        explain(SOURCE, 'reset', owner_id=identity, triggered=False, reason='probability_failed')
        return EquipmentEffects()
    explain(SOURCE, 'reset', owner_id=identity, cooldown=cooldown, probability=probability_percent / 100)
    return EquipmentEffects(state_events=[
        StateEvent(source_id=identity, key=RESET_KEY, operation='activate'),
        StateEvent(source_id=identity, key=COOLDOWN_KEY, operation='activate', duration=cooldown)])


class SacrificialSword(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return reset_skill_cooldown(context, request, skill, result, hit_context)
