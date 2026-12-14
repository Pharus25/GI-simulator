"""弥坚骨：冲刺或替代冲刺后，普通攻击命中按实时总攻击力附加基础伤害（至多 18 次或 7 秒）。"""
from gi_simulator.models.events import StateEvent
from gi_simulator.models.trace import BuffUsage
from ...common import is_sprint
from ...explanation import effect_origin, explain, observe
from ...types import EquipmentEffect, EquipmentEffects, HitModifier, StateChange
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import BUFF_DURATION, KEY, MAX_STACKS, PASSIVE_NAME, SOURCE, WINDOW_KEY


def holder_index(context, request):
    return next(i for i, m in enumerate(request.party) if m.character.id == context.character.id)


def on_sprint_cast(context, request):
    """装备者在场施放冲刺或替代冲刺时激活或重置 18 次 / 7 秒窗口。"""
    identity = context.character.id
    if not is_sprint(request) or request.followup is not None:
        return EquipmentEffects()
    index = holder_index(context, request)
    if request.active_index != index:
        observe(SOURCE, 'sprint_activate', owner_id=identity, reason='holder_off_field')
        return EquipmentEffects()
    state = context.state.effect(SOURCE)
    new_state = state.model_copy(update={'stacks': MAX_STACKS})
    explain(SOURCE, 'sprint_activate', owner_id=identity, stacks=MAX_STACKS, duration=BUFF_DURATION)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, new_state)],
        state_events=[
            StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=BUFF_DURATION),
        ],
    )


def sturdy_bone_hit(context, request, skill, hit_context):
    """装备者在场时自身普通攻击命中：按实时总攻击力附加基础伤害并消耗 1 次。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    index = holder_index(context, request)
    if request.caster_index != index or request.active_index != index:
        return None
    if skill.damage_type != 'normal' or not hit_context.hit:
        return None
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if state.stacks <= 0:
        observe(SOURCE, 'normal_additive', owner_id=identity, reason='no_stacks')
        return None
    meta, _, _, (ratio,) = resolve_weapon_properties(context.weapon)
    atk = resolve_member_stats(request, index)['attack']
    addition = ratio / 100 * atk
    remaining = state.stacks - 1
    explain(SOURCE, 'normal_additive', owner_id=identity, addition=addition, remaining_stacks=remaining)
    usage = BuffUsage(
        name=f'{meta["name"]}·{PASSIVE_NAME}',
        origin=effect_origin(SOURCE, 'normal_additive', identity),
        recipient_id=identity,
        values={'additive_base_damage': addition},
        category='modifier',
    )
    new_state = state.model_copy(update={'stacks': remaining})
    events = (
        [StateEvent(source_id=identity, key=WINDOW_KEY, operation='clear')]
        if remaining == 0
        else []
    )
    return HitModifier(
        additive_base_damage=addition,
        usages=[usage],
        effects=EquipmentEffects(
            state_changes=[StateChange(identity, SOURCE, new_state)],
            state_events=events,
        ),
    )


def expire_in_place(state, key):
    if key == WINDOW_KEY:
        state.stacks = 0
    else:
        raise ValueError(f'Unknown Sturdy Bone window: {key}')


def activate_sturdy_bone(request, source_id, *, explanation=None):
    """显式接口：等同装备者在场冲刺，激活或重置 18 次加成窗口；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: setattr(s, 'stacks', MAX_STACKS),
        label='Sturdy Bone', explanation=explanation, window='activate',
    )


def expire_sturdy_bone(request, source_id, *, explanation=None):
    """显式接口：使 7 秒加成窗口到期；返回新请求。"""
    return update_holder_state(
        request, source_id, SOURCE, KEY, lambda s: expire_in_place(s, WINDOW_KEY),
        label='Sturdy Bone', explanation=explanation, window='window',
    )


class SturdyBone(EquipmentEffect):
    def on_cast(self, context, request):
        return on_sprint_cast(context, request)

    def party_hit(self, context, request, skill, hit_context):
        return sturdy_bone_hit(context, request, skill, hit_context)
