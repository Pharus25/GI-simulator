"""试作澹月：重击命中要害后提升攻击力，持续 10 秒；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from ...explanation import collected, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, InputChange, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_KEY, DURATION, KEY, PASSIVE_NAME, SOURCE
from .models import PrototypeCrescentInputs


def collect_passive_buffs(context):
    state = context.state.effect(SOURCE)
    if not state.active:
        return []
    meta, _, _, (attack_percent,) = resolve_weapon_properties(context.weapon)
    return [collected(
        Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', attack_percent=attack_percent),
        SOURCE, 'attack', owner_id=context.character.id,
    )]


def trigger_weak_point(context, request, skill, result, hit_context):
    identity = context.character.id
    inputs = request.equipment_inputs.get(identity, {}).get(SOURCE)
    has_explicit_input = isinstance(inputs, PrototypeCrescentInputs) and inputs.weak_point_hit
    consumed = [InputChange(identity, SOURCE, PrototypeCrescentInputs(weak_point_hit=False))] if has_explicit_input else []

    if not hit_context.hit:
        observe(SOURCE, 'attack', owner_id=identity, reason='hit_missed')
        return EquipmentEffects(input_changes=consumed)
    if context.off_field:
        observe(SOURCE, 'attack', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects(input_changes=consumed)
    if skill.reaction_damage is not None or skill.damage_type != 'charged':
        observe(SOURCE, 'attack', owner_id=identity, reason='not_charged_attack')
        return EquipmentEffects(input_changes=consumed)

    params = getattr(request.action, 'params', {})
    weak_point = params.get('weakspot', 0) == 1 or has_explicit_input
    if not weak_point:
        observe(SOURCE, 'attack', owner_id=identity, reason='not_weak_point')
        return EquipmentEffects(input_changes=consumed)

    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'active': True})
    explain(SOURCE, 'attack', owner_id=identity, duration=DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        input_changes=consumed,
        state_events=[StateEvent(source_id=identity, key=BUFF_KEY, operation='refresh', duration=DURATION)],
    )


def expire_in_place(state, key):
    if key != BUFF_KEY:
        raise ValueError(f'Unknown Prototype Crescent window: {key}')
    state.active = False


def expire_prototype_crescent(request, source_id, *, explanation=None):
    """显式接口：10 秒持续时间结束；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, BUFF_KEY),
        label='Prototype Crescent', explanation=explanation, window=BUFF_KEY,
    )


class PrototypeCrescent(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_hit(self, context, request, skill, result, hit_context):
        return trigger_weak_point(context, request, skill, result, hit_context)
