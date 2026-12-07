"""来歆余响：普通攻击命中时按递增概率触发幽谷祝祀，追加攻击力比例的基础伤害；二件套由 ARTIFACT_RULES 收集。

gcsim ``OnEnemyHit``（伤害结算前）：攻击者为装备者、装备者在场、普通攻击；在 0.05 秒窗口内直接追加伤害，否则 0.2 秒
间隔就绪时判定：失败概率 +20%，成功追加本次伤害、开启窗口并恢复 36%。
"""
from gi_simulator.extensions.registry import equipment_input
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffUsage
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ...explanation import explain, effect_origin
from .definition import (SOURCE, BASE_CHANCE, CHANCE_STEP, ATTACK_RATIO, WINDOW_DURATION, INTERVAL, EFFECT_NAME,
                         WINDOW_KEY, ICD_KEY)


def holder_index(context, request):
    return next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)


def needs_roll(state):
    return not state.window and state.ready


def addition(context, request, index, mechanism, effects):
    from gi_simulator.engine.member_stats import resolve_member_stats
    identity = context.character.id
    value = ATTACK_RATIO / 100 * resolve_member_stats(request, index)['attack']
    explain(SOURCE, mechanism, owner_id=identity, addition=value)
    usage = BuffUsage(name=f'来歆余响·{EFFECT_NAME}', origin=effect_origin(SOURCE, 'damage', identity),
                      recipient_id=identity, values={'additive_base_damage': value}, category='modifier')
    return HitModifier(additive_base_damage=value, usages=[usage], effects=effects)


def echoes_hit(context, request, skill, hit_context):
    index = holder_index(context, request)
    if (request.caster_index != index or request.active_index != index or not hit_context.hit
            or skill.damage_type != 'normal'):
        return None
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if state.window:
        return addition(context, request, index, 'damage', EquipmentEffects())
    if not state.ready:
        explain(SOURCE, 'roll', owner_id=identity, triggered=False, reason='cooldown_not_ready')
        return None
    proc = True if state.chance >= 1 else equipment_input(hit_context, identity, SOURCE, hit=True).proc
    if proc is None:
        raise ValueError('Echoes of an Offering requires an explicit probability outcome (proc)')
    icd = StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)
    if not proc:
        chance = state.chance + CHANCE_STEP
        explain(SOURCE, 'roll', owner_id=identity, triggered=False, reason='probability_failed', chance=chance)
        return HitModifier(effects=EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'ready': False, 'chance': chance}))],
            state_events=[icd]))
    new = state.model_copy(update={'window': True, 'ready': False, 'chance': BASE_CHANCE})
    return addition(context, request, index, 'roll', EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new)],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION),
                      icd]))


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.window = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Echoes of an Offering window: {key}')


class EchoesOfAnOffering(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现四件套。"""

    def party_hit(self, context, request, skill, hit_context):
        return echoes_hit(context, request, skill, hit_context)
