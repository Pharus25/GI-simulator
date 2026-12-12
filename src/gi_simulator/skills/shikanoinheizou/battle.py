"""鹿野院平藏的时间相关特例：长按蓄力叠层、产球、聚风真眼延迟、突破一冷却、一命攻速与变格到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import ReactionEvent, StateEvent
from .definition import (
    A1_ICD_FRAMES,
    C1_ATK_SPD,
    C1_DURATION,
    C1_ICD,
    DEFINITION,
    HOLD_FULL_PENALTY_FRAMES,
    HOLD_STACK_INTERVAL_FRAMES,
    IRIS_DELAY_FRAMES,
    IRIS_ELEMENTS,
    MAX_DECLENSION,
    SKILL_PARAMS,
    SKILL_PARTICLE_GATE_FRAMES,
    SWIRL_REACTIONS,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    expire_in_place,
    grant_declension_in_place,
    parse_skill_hold,
    record_rule,
)
from .models import ShikanoinheizouHitInputs


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _is_hold_skill(key: str, params) -> bool:
    return key == 'skill_hold' or (key == 'skill' and parse_skill_hold(params))


def _hold_delay(state, key: str, params) -> int:
    if not _is_hold_skill(key, params):
        return 0
    stacks = state.declension_stacks if state is not None else 0
    if stacks >= MAX_DECLENSION:
        return HOLD_FULL_PENALTY_FRAMES
    return HOLD_STACK_INTERVAL_FRAMES * (MAX_DECLENSION - stacks)


def adjust_timing(ctx, key, previous, timing, origins) -> None:
    delay = _hold_delay(ctx.state, key, ctx.action_params)
    if delay <= 0:
        return
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [f + delay for f in timing.hit_frames]
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames += delay
    if timing.snapshot_frame is not None:
        timing.snapshot_frame += delay
    if timing.cooldown_start_frame is not None:
        timing.cooldown_start_frame += delay
    for transition, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{transition}') == 'builtin':
            timing.transition_frames[transition] = value + delay


def sample_cast(ctx, execution) -> None:
    key = getattr(execution.action, 'key', '')
    params = getattr(execution.action, 'params', None)
    if not _is_hold_skill(key, params) or ctx.state is None:
        return
    current = ctx.state.declension_stacks
    if current >= MAX_DECLENSION:
        return
    duration = DEFINITION.named_parameter('declension_duration', 10)
    for step in range(1, MAX_DECLENSION - current + 1):
        target_frame = execution.start + HOLD_STACK_INTERVAL_FRAMES * step

        def add_stack(exec_ref=execution):
            fg = ctx.foreground
            if fg is None or fg.actor != ctx.owner or fg.start != exec_ref.start or ctx.state is None:
                return
            stacks = grant_declension_in_place(ctx.state, 1)
            ctx.state_event(
                StateEvent(
                    source_id=ID,
                    key='shikanoinheizou.declension',
                    operation='refresh',
                    duration=duration,
                )
            )
            record_rule('skill_charge', True, '长按蓄力获得 1 层变格', stacks=stacks)

        ctx.schedule(target_frame, add_stack)


def prepare_hit(ctx, execution, hit) -> None:
    if execution.actor != ctx.owner or getattr(execution.action, 'key', '') != 'burst':
        return
    present = ctx.absorbable_elements
    element = next((e for e in IRIS_ELEMENTS if e in present), None)
    if element is not None:
        hit.character_inputs[ctx.owner] = ShikanoinheizouHitInputs(iris_element=element)


def resolved(ctx, execution, skill) -> None:
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'skill':
        return
    if not execution.command.hit or not ctx.ready('particles'):
        return
    ctx.gate('particles', SKILL_PARTICLE_GATE_FRAMES)
    stacks = ctx.state.declension_stacks if ctx.state is not None else 0
    if stacks >= MAX_DECLENSION:
        count = 3
    elif stacks >= 2:
        count = 3 if ctx.random() < 0.5 else 2
    else:
        count = 2
    ctx.particles(count, 'anemo')


def on_event(ctx, event) -> None:
    if (
        not isinstance(event, ReactionEvent)
        or event.source_id != ctx.owner
        or event.reaction.value not in SWIRL_REACTIONS
    ):
        return
    if ctx.member.character.ascension < 1 or ctx.active_id != ctx.owner or not ctx.ready('a1'):
        return
    if ctx.state is None:
        return
    ctx.gate('a1', A1_ICD_FRAMES)
    stacks = grant_declension_in_place(ctx.state, 1)
    duration = DEFINITION.named_parameter('declension_duration', 10)
    ctx.state_event(
        StateEvent(
            source_id=ID,
            key='shikanoinheizou.declension',
            operation='refresh',
            duration=duration,
        )
    )
    record_rule('a1', True, '在场触发扩散反应，获得 1 层变格', stacks=stacks)


def after_switch(ctx) -> None:
    if _cons(ctx) < 1 or not ctx.ready('c1'):
        return
    ctx.gate('c1', round(C1_ICD * 60))
    ctx.gate('c1_buff', round(C1_DURATION * 60))
    stacks = None
    if ctx.state is not None:
        stacks = grant_declension_in_place(ctx.state, 1)
        duration = DEFINITION.named_parameter('declension_duration', 10)
        ctx.state_event(
            StateEvent(
                source_id=ID,
                key='shikanoinheizou.declension',
                operation='refresh',
                duration=duration,
            )
        )
    record_rule('c1', True, '一命登场：普攻攻速 +15%，获得 1 层变格', stacks=stacks)


def attack_speed(ctx) -> float:
    if _cons(ctx) >= 1 and not ctx.ready('c1_buff'):
        return C1_ATK_SPD / 100.0
    return 0.0


def followup_delay(ctx, followup, ordinal) -> int | None:
    source = followup.skill.source
    if source is not None and source.key == 'windmuster_iris':
        return IRIS_DELAY_FRAMES
    return None


def expire_state(ctx, key, target) -> bool:
    name = key.removeprefix('shikanoinheizou.')
    if not key.startswith('shikanoinheizou.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter() -> BattleAdapter:
    return BattleAdapter(
        normal_count=5,
        action_params={'skill': SKILL_PARAMS},
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        prepare_hit=prepare_hit,
        resolved=resolved,
        on_event=on_event,
        after_switch=after_switch,
        attack_speed=attack_speed,
        followup_delay=followup_delay,
        expire_state=expire_state,
    )
