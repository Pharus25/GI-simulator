"""白铁大剑与反曲弓：在场命中击败敌人时按生命值上限回复装备者生命值。"""
from gi_simulator.engine.healing import calculate_healing
from gi_simulator.engine.snapshots import member_inputs
from gi_simulator.models.actions import ActionEffects, HealingEffect
from gi_simulator.models.enums import ScalingStat
from gi_simulator.models.healing import Healing, HealingRequest
from gi_simulator.models.health import HealthChange
from ...explanation import explain
from ...types import EquipmentEffect, EquipmentEffects, InputChange
from ..builds import resolve_weapon_properties
from .definition import PASSIVE_NAME
from .models import WhiteIronGreatswordInputs


def heal_effect(weapon):
    """一次收割回复：按装备者生命值上限百分比回复装备者自身生命值。"""
    meta, _, _, (healing_pct,) = resolve_weapon_properties(weapon)
    name = f'{meta["name"]}·{PASSIVE_NAME}'
    return ActionEffects(healings=[HealingEffect(
        scaling_owner='target',
        target='caster',
        healing=Healing(name=name, scaling_stat=ScalingStat.HP, multiplier=healing_pct),
    )])


def trigger_defeat_heal(context, request, skill, result, hit_context):
    source = f'weapon:{context.weapon.key}'
    identity = context.character.id
    if not hit_context.hit:
        return EquipmentEffects()
    inputs = request.equipment_inputs.get(identity, {}).get(source)
    if not (inputs and inputs.enemy_defeated):
        return EquipmentEffects()
    consumed = [InputChange(identity, source, WhiteIronGreatswordInputs(enemy_defeated=False))]
    if context.off_field:
        explain(source, 'heal', owner_id=identity, triggered=False, reason='off_field')
        return EquipmentEffects(input_changes=consumed)

    fresh = request.model_copy(update={'stat_snapshot': None})
    effects = heal_effect(context.weapon)
    healing_spec = effects.healings[0].healing
    holder_index = request.caster_index
    buffs, state, off_field, _ = member_inputs(fresh, holder_index)
    resolved = calculate_healing(HealingRequest(
        caster=context.character,
        target=context.character,
        healing=healing_spec,
        scaling_owner='target',
        caster_artifacts=context.artifacts,
        target_artifacts=context.artifacts,
        caster_weapon=context.weapon,
        target_weapon=context.weapon,
        caster_equipment_state=state,
        target_equipment_state=state,
        caster_off_field=off_field,
        target_off_field=off_field,
        caster_buffs=buffs,
        target_buffs=buffs,
    ))
    explain(source, 'heal', owner_id=identity, healing_from_max_hp=healing_spec.multiplier, amount=resolved.amount)
    return EquipmentEffects(
        input_changes=consumed,
        health_changes=[HealthChange(source_id=identity, target_id=identity, amount=resolved.amount, reason='healing')],
    )


class WhiteIronGreatsword(EquipmentEffect):
    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_defeat_heal(context, request, skill, result, hit_context)

    def on_enemy_defeat(self, context, request):
        from types import SimpleNamespace
        source = f'weapon:{context.weapon.key}'
        request.equipment_inputs.setdefault(context.character.id, {})[source] = WhiteIronGreatswordInputs(enemy_defeated=True)
        return trigger_defeat_heal(context, request, None, None, SimpleNamespace(hit=True))
