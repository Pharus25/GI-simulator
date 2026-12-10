"""凝光：引擎 Hook（非战斗模式下的状态初始化、普攻星璇、显式 A4 与状态到期）。"""
from gi_simulator.models.actions import ActionRequest
from gi_simulator.models.events import StateEvent
from gi_simulator.skills.hooks import CharacterHooks
from .definition import A4_NAME
from .mechanics import (
    ID,
    a4_applied_effect,
    award_star_jade,
    handle_state_event,
    initialize_state,
    inputs_of,
    owner,
    record_rule,
    state_of,
)


def _initialize(request: ActionRequest) -> None:
    initialize_state(request)


def _after_hit(request: ActionRequest, resolution, context, effects, health_events):
    state = state_of(request)
    if state is None or state.battle_managed:
        return
    if not getattr(context, "hit", True):
        return
    if effects.damages and resolution.skill is not effects.damages[0]:
        return
    source = getattr(resolution.skill, "source", None)
    if source is None or source.character_id != ID or source.key != "normal_attack":
        return
    idx, _ = owner(request)
    on_field = idx is not None and request.active_index == idx
    award_star_jade(state, on_field=on_field)


def _on_event(request: ActionRequest, event, effects):
    if isinstance(event, StateEvent):
        handle_state_event(request, event)
    state = state_of(request)
    inputs = inputs_of(request)
    if state is not None and inputs is not None and inputs.trigger_a4 and state.screen_active:
        _, member = owner(request)
        if member is not None and member.character.ascension >= 4:
            record_rule("a4", True, f"{A4_NAME}：显式触发穿过璇玑屏", target_index=request.active_index)
            effects.applied_effects.append(a4_applied_effect(request.active_index))


def combat_hooks() -> CharacterHooks:
    return CharacterHooks(
        initialize=_initialize,
        after_hit=_after_hit,
        on_event=_on_event,
    )
