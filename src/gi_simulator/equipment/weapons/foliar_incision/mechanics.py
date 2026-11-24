"""裁叶萃光：暴击率；普攻造成元素伤害后获得「裁叶」，普攻与战技按元素精通追加基础伤害。返回描述，不修改调用方状态。"""
from enka.enums.gi import Element
from gi_simulator.models import Buff
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffUsage
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import SOURCE, KEY, EFFECT_NAME, USES, DURATION, INTERVAL, DAMAGE_TYPES, WINDOW_KEY, ICD_KEY


def holder_index(context, request):
    return next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)


def collect_passive_buffs(context):
    meta, _, _, (crit_rate, _) = resolve_weapon_properties(context.weapon)
    return [collected(Buff(name=meta['name'], crit_rate=crit_rate), SOURCE, 'crit_rate', owner_id=context.character.id)]


def foliar_hit(context, request, skill, hit_context):
    """装备者在场时自己的普攻或战技命中：未持有「裁叶」时，普攻元素伤害获得它（本次不加成）；持有时追加
    元素精通比例的基础伤害并消耗一次（gcsim：命中前判定）。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    index = holder_index(context, request)
    if (request.caster_index != index or request.active_index != index or not hit_context.hit
            or skill.damage_type not in DAMAGE_TYPES):
        return None
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if state.ready and skill.damage_type == 'normal' and skill.element != Element.NONE:
        explain(SOURCE, 'gain', owner_id=identity, uses=USES, duration=DURATION)
        return HitModifier(effects=EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'uses': USES, 'ready': False}))],
            state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=DURATION),
                          StateEvent(source_id=identity, key=ICD_KEY, operation='refresh', duration=INTERVAL)]))
    if not state.uses:
        return None
    _, _, _, (_, ratio) = resolve_weapon_properties(context.weapon)
    addition = ratio / 100 * resolve_member_stats(request, index)['elemental_mastery']
    uses = state.uses - 1
    explain(SOURCE, 'damage', owner_id=identity, addition=addition, remaining=uses)
    usage = BuffUsage(name=f'裁叶萃光·{EFFECT_NAME}', origin=effect_origin(SOURCE, 'damage', identity),
                      recipient_id=identity, values={'additive_base_damage': addition}, category='modifier')
    events = [] if uses else [StateEvent(source_id=identity, key=WINDOW_KEY, operation='clear')]
    return HitModifier(additive_base_damage=addition, usages=[usage], effects=EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'uses': uses}))], state_events=events))


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.uses = 0
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Light of Foliar Incision window: {key}')


def expire_foliar(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'window'（「裁叶」12 秒结束）或 'icd'（获得间隔结束）；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
                               label='Light of Foliar Incision', explanation=explanation, window=window)


class LightOfFoliarIncision(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def party_hit(self, context, request, skill, hit_context):
        return foliar_hit(context, request, skill, hit_context)
