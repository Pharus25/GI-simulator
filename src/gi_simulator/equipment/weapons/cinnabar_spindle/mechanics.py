"""辰砂之纺锤：元素战技命中按防御力附加基础伤害。"""
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffUsage
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ...explanation import explain, observe, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import ICD_KEY, KEY, PASSIVE_NAME, SOURCE, WINDOW_DURATION, WINDOW_KEY


def holder_index(context, request):
    return next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)


def cinnabar_hit(context, request, skill, hit_context):
    """装备者的元素战技命中：窗口内或首次命中时按实时防御力附加基础伤害（含本段与后台）。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    index = holder_index(context, request)
    if request.caster_index != index or skill.damage_type != 'skill' or not hit_context.hit:
        return None
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.ready:
        observe(SOURCE, 'damage', owner_id=identity, reason='icd_not_ready')
        return None
    meta, _, _, (ratio,) = resolve_weapon_properties(context.weapon)
    defense = resolve_member_stats(request, index)['defense']
    addition = ratio / 100 * defense
    explain(SOURCE, 'damage', owner_id=identity, addition=addition, window_active=state.active)
    usage = BuffUsage(
        name=f'{meta["name"]}·{PASSIVE_NAME}',
        origin=effect_origin(SOURCE, 'damage', identity),
        recipient_id=identity,
        values={'additive_base_damage': addition},
        category='modifier',
    )
    if state.active:
        return HitModifier(additive_base_damage=addition, usages=[usage])
    new_state = state.model_copy(update={'active': True})
    return HitModifier(
        additive_base_damage=addition,
        usages=[usage],
        effects=EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION)],
        ),
    )


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.active = False
        state.ready = False
    elif key == ICD_KEY:
        state.ready = True
    else:
        raise ValueError(f'Unknown Cinnabar Spindle window: {key}')


def expire_cinnabar(request, source_id, window, *, explanation=None):
    """显式接口：``window`` 为 'window'（0.1 秒窗口结束进入限频）或 'icd'（1.5 秒限频结束）；返回新请求。"""
    key = f'{KEY}.{window}'
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, key),
        label='Cinnabar Spindle', explanation=explanation, window=window,
    )


class CinnabarSpindle(EquipmentEffect):
    def party_hit(self, context, request, skill, hit_context):
        return cinnabar_hit(context, request, skill, hit_context)
