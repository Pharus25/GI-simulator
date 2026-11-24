"""赤月之形：重击命中赋予生命之契；具有生命之契时按数值提升伤害。返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.models.health import HealthChange
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, PASSIVE_NAME, BOND, INTERVAL, THRESHOLD, ICD_KEY


def holder_index(context, request):
    return next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)


def bond_buffs(context, request):
    """命中时按装备者当前的生命之契判断增伤（gcsim 同）。"""
    health = request.health_states.get(context.character.id)
    if health is None or health.bond <= 0:
        return []
    _, _, _, (low, high) = resolve_weapon_properties(context.weapon)
    bonus = low + (high if health.bond_ratio >= THRESHOLD / 100 else 0)
    return [collected(Buff(name=f'赤月之形·{PASSIVE_NAME}', damage_bonus=bonus), SOURCE, 'damage',
                      owner_id=context.character.id)]


def grant_bond(context, request, skill, result, hit_context):
    """装备者在场时重击命中：赋予生命值上限 25% 的生命之契（14 秒一次）。"""
    identity = context.character.id
    state = context.state.effect(SOURCE)
    index = holder_index(context, request)
    if (skill.damage_type != 'charged' or not hit_context.hit or not state.ready or request.active_index != index
            or identity not in request.health_states):
        return EquipmentEffects()
    amount = BOND / 100 * request.health_states[identity].maximum
    explain(SOURCE, 'bond', owner_id=identity, bond=amount)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'ready': False}))],
        state_events=[StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)],
        health_changes=[HealthChange(source_id=identity, target_id=identity, amount=amount, reason='bond')])


def expire_in_place(state, key):
    if key != ICD_KEY:
        raise ValueError(f"Unknown Crimson Moon's Semblance window: {key}")
    state.ready = True


def expire_crimson_moon(request, source_id, *, explanation=None):
    """显式接口：14 秒间隔结束；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, ICD_KEY),
                               label="Crimson Moon's Semblance", explanation=explanation, window='icd')


class CrimsonMoonsSemblance(EquipmentEffect):
    def hit_buffs(self, context, request, skill, hit_context):
        return bond_buffs(context, request)

    def on_hit(self, context, request, skill, result, hit_context):
        return grant_bond(context, request, skill, result, hit_context)
