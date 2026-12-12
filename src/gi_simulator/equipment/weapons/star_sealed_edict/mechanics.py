"""秘星典谕：被动规则与引擎阶段编排；返回描述，不修改调用方状态。"""
from gi_simulator.models import Buff
from gi_simulator.models.enums import Reaction
from gi_simulator.models.events import ReactionEvent, StateEvent
from gi_simulator.models.reactions import ReactionModifier
from ...common import cast_kind
from ...types import EquipmentEffect, EquipmentEffects, StateChange
from ...explanation import explain, collected, effect_origin
from ..builds import resolve_weapon_properties
from ..windows import update_holder_state
from .definition import KEY, MAX_STACKS, PASSIVE_NAME, SOURCE, STACK_NAME, WINDOW_DURATION, WINDOW_KEY, WINDOW_NAME


def collect_passive_buffs(context):
    """常驻暴伤；「晶质调合」与「炬中法度」的元素精通，以及按层数的星超导暴伤。"""
    meta, _, _, (crit_damage, mastery, stack_mastery, stellar_crit) = resolve_weapon_properties(context.weapon)
    identity = context.character.id
    state = context.state.effect(SOURCE)
    buffs = [collected(Buff(name=f'{meta["name"]}·{PASSIVE_NAME}', crit_damage=crit_damage), SOURCE, 'crit_damage',
                       owner_id=identity)]
    if not state.active:
        return buffs
    buffs.append(collected(Buff(name=f'{meta["name"]}·{WINDOW_NAME}', elemental_mastery=mastery), SOURCE, 'window',
                           owner_id=identity))
    if state.stacks:
        name = f'{meta["name"]}·{STACK_NAME}×{state.stacks}'
        buffs.append(collected(Buff(name=name, elemental_mastery=stack_mastery * state.stacks), SOURCE, 'stack',
                               owner_id=identity))
        modifier = ReactionModifier(
            name=name, origin=effect_origin(SOURCE, 'stellar_crit_damage', identity),
            reactions={Reaction.STELLAR_CONDUCT}, crit_damage=stellar_crit * state.stacks,
        )
        buffs.append(collected(Buff(name=name, reaction_modifiers=[modifier]), SOURCE, 'stellar_crit_damage',
                               owner_id=identity))
    return buffs


def start_window(context, request):
    """施放元素战技（前后台均可）：开始或刷新「晶质调合」，并清空已有的「炬中法度」。"""
    if cast_kind(request) != 'skill' or request.followup is not None:
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    explain(SOURCE, 'window', owner_id=identity, duration=WINDOW_DURATION, cleared_stacks=state.stacks)
    return EquipmentEffects(
        state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'active': True, 'stacks': 0}))],
        state_events=[StateEvent(source_id=identity, key=WINDOW_KEY, operation='refresh', duration=WINDOW_DURATION)])


def gain_stack(context, request, event):
    """「晶质调合」期间队伍中任意角色触发元素反应：获得一层「炬中法度」，不刷新持续时间。"""
    # 燃烧只在开始时计为触发反应（与饰金之梦、教官等一致）。
    if not isinstance(event, ReactionEvent) or event.ongoing:
        return EquipmentEffects()
    if all(member.character.id != event.source_id for member in request.party):
        return EquipmentEffects()
    identity = context.character.id
    state = context.state.effect(SOURCE)
    if not state.active or state.stacks >= MAX_STACKS:
        explain(SOURCE, 'stack', owner_id=identity, triggered=False,
                reason='max_stacks' if state.active else 'window_inactive')
        return EquipmentEffects()
    stacks = state.stacks + 1
    explain(SOURCE, 'stack', owner_id=identity, stacks=stacks, reaction=event.reaction.value)
    return EquipmentEffects(state_changes=[StateChange(identity, SOURCE, state.model_copy(update={'stacks': stacks}))])


def expire_in_place(state, key):
    if key != WINDOW_KEY:
        raise ValueError(f'Unknown Star-Sealed Edict window: {key}')
    state.stacks = 0
    state.active = False


def expire_star_sealed_edict(request, source_id, *, explanation=None):
    """显式接口：「晶质调合」结束，一并清除「炬中法度」；返回新请求。"""
    return update_holder_state(request, source_id, SOURCE, KEY, lambda state: expire_in_place(state, WINDOW_KEY),
                               label='Star-Sealed Edict', explanation=explanation, window='window')


class StarSealedEdict(EquipmentEffect):
    def collect_buffs(self, context):
        return collect_passive_buffs(context)

    def on_cast(self, context, request):
        return start_window(context, request)

    def on_event(self, context, request, event):
        return gain_stack(context, request, event)
