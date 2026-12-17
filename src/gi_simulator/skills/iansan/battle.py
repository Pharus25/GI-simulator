"""伊安珊的时间相关特例：夜魂加持持续消耗与退出、疾速雷霆飞缒映射、冲刺/跳跃消耗、动能标示每0.3秒刷新与每秒恢复、战技产球。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from .definition import (
    BURST_NIGHTSOUL,
    BURST_NIGHTSOUL_DELAY,
    BURST_REFRESH_INTERVAL_FRAMES,
    BURST_RESTORE_INTERVAL_FRAMES,
    DASH_NIGHTSOUL_COST,
    JUMP_AFTER_DASH_NIGHTSOUL_COST,
    NIGHTSOUL_DRAIN_INTERVAL_FRAMES,
    NIGHTSOUL_DRAIN_PER_TICK,
    NIGHTSOUL_EXIT_THRESHOLD,
    NIGHTSOUL_MAX,
    SKILL_NIGHTSOUL_DELAY,
    SKILL_PARTICLES,
)
from .mechanics import (
    EXPIRY_KEYS,
    consume_nightsoul,
    enter_nightsoul,
    exit_nightsoul,
    expire_in_place,
    generate_nightsoul,
    restore_points_tick,
    update_burst_atk_bonus,
)

# gcsim internal/characters/iansan/asc.go:36,40,103,115、cons.go:21,30（AddStatus + StatusIsActive）：
# 冷却状态在到期当帧仍有效，与显式模式共用 StateEvent，故在到期帧 +1 帧（priority=0）清除。
ICD_KEYS = ("iansan.a1_icd", "iansan.a4_icd", "iansan.c1_icd")

TALENT_CATEGORIES = {
    "swift_stormflight": "normal",
}


def resolve_action(state, key: str) -> str:
    if state is None:
        return key
    if key == "charged_attack" and (state.blessing or state.fast_skill):
        return "swift_stormflight"
    if state.fast_skill and key.startswith("normal_attack_"):
        return "swift_stormflight"
    return key


def battle_adapter() -> BattleAdapter:
    particle_eligible = False
    dash_before_jump = False

    def run(ctx, effects: ActionEffects, name: str) -> None:
        if (
            effects.emitted_events
            or effects.state_events
            or effects.energy_events
            or effects.healings
        ):
            ctx.run_effects(effects, name)

    def initialize(ctx, supplied) -> None:
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def start_blessing_timers(ctx) -> None:
        version = ctx.version("blessing")

        def drain() -> None:
            if not ctx.current("blessing", version) or ctx.state is None or not ctx.state.blessing:
                return
            effects = ActionEffects()
            consume_nightsoul(ctx.state, effects, NIGHTSOUL_DRAIN_PER_TICK, ctx.member)
            run(ctx, effects, "伊安珊夜魂值消耗")
            if ctx.state.blessing and ctx.state.nightsoul > NIGHTSOUL_EXIT_THRESHOLD:
                ctx.schedule(ctx.frame + NIGHTSOUL_DRAIN_INTERVAL_FRAMES, drain)

        ctx.schedule(ctx.frame + NIGHTSOUL_DRAIN_INTERVAL_FRAMES, drain)

    def start_burst_timers(ctx) -> None:
        version = ctx.version("burst")

        def refresh_atk() -> None:
            if not ctx.current("burst", version) or ctx.state is None or not ctx.state.burst_active:
                return
            update_burst_atk_bonus(ctx.world, ctx.state)
            ctx.schedule(ctx.frame + BURST_REFRESH_INTERVAL_FRAMES, refresh_atk)

        def restore_points() -> None:
            if not ctx.current("burst", version) or ctx.state is None:
                return
            effects = ActionEffects()
            keep = restore_points_tick(ctx.world, ctx.state, ctx.member, effects)
            run(ctx, effects, "动能标示恢复夜魂值")
            if keep and ctx.state.burst_active:
                ctx.schedule(ctx.frame + BURST_RESTORE_INTERVAL_FRAMES, restore_points)

        ctx.schedule(ctx.frame + BURST_REFRESH_INTERVAL_FRAMES, refresh_atk)
        ctx.schedule(ctx.frame + BURST_RESTORE_INTERVAL_FRAMES, restore_points)

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        nonlocal dash_before_jump
        fg = ctx.foreground
        dash_before_jump = (
            key == "jump"
            and fg is not None
            and fg.actor == ctx.owner
            and fg.key == "dash"
            and ctx.frame <= fg.end
        )

    def sample_cast(ctx, execution) -> None:
        nonlocal particle_eligible
        if execution.actor != ctx.owner or ctx.state is None:
            return
        key = getattr(execution.action, "key", "")

        if key == "skill":
            particle_eligible = True

            def on_skill_ns() -> None:
                if ctx.state is None:
                    return
                effects = ActionEffects()
                enter_nightsoul(ctx.state, effects, NIGHTSOUL_MAX)
                run(ctx, effects, "电掣雷驰夜魂加持")

            ctx.schedule(execution.start + SKILL_NIGHTSOUL_DELAY, on_skill_ns)

        elif key == "burst":
            def on_burst_ns() -> None:
                if ctx.state is None:
                    return
                effects = ActionEffects()
                if not ctx.state.blessing:
                    enter_nightsoul(ctx.state, effects, BURST_NIGHTSOUL)
                else:
                    generate_nightsoul(ctx.state, effects, BURST_NIGHTSOUL)
                run(ctx, effects, "力的三原理夜魂值")

            ctx.schedule(execution.start + BURST_NIGHTSOUL_DELAY, on_burst_ns)

        elif key == "dash" and ctx.state.blessing:
            effects = ActionEffects()
            consume_nightsoul(ctx.state, effects, DASH_NIGHTSOUL_COST, ctx.member)
            run(ctx, effects, "冲刺消耗夜魂值")

        elif key == "jump" and dash_before_jump and ctx.state.blessing:
            effects = ActionEffects()
            consume_nightsoul(ctx.state, effects, JUMP_AFTER_DASH_NIGHTSOUL_COST, ctx.member)
            run(ctx, effects, "冲刺跳跃消耗夜魂值")

    def state_event(ctx, event) -> bool:
        if event.key == "iansan.blessing":
            if event.operation == "activate":
                start_blessing_timers(ctx)
                return True
            if event.operation == "clear":
                ctx.version("blessing")
                ctx.version("burst")
                return True
        if event.key == "iansan.burst":
            if event.operation == "activate":
                start_burst_timers(ctx)
                return True
            if event.operation == "clear":
                ctx.version("burst")
                return True
        if event.key in ICD_KEYS and event.duration is not None:
            key, version = event.key, ctx.version(event.key)

            def expire_icd():
                if ctx.current(key, version):
                    expire_state(ctx, key, None)

            ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + 1, expire_icd, priority=0)
            return True
        return False

    def expire_state(ctx, key, target) -> bool:
        name = key.removeprefix("iansan.")
        if not key.startswith("iansan.") or name not in EXPIRY_KEYS:
            return False
        if name == "blessing":
            effects = ActionEffects()
            exit_nightsoul(ctx.state, effects)
            run(ctx, effects, "夜魂加持到期")
            return True
        expire_in_place(ctx.world, name)
        return True

    def resolved(ctx, execution, skill) -> None:
        nonlocal particle_eligible
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key == "skill_rush" and particle_eligible:
            particle_eligible = False
            ctx.particles(SKILL_PARTICLES, "electro")

    return BattleAdapter(
        initialize=initialize,
        resolve_action=resolve_action,
        talent_categories=TALENT_CATEGORIES,
        uncounted_keys=frozenset({"swift_stormflight"}),
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        state_event=state_event,
        expire_state=expire_state,
        resolved=resolved,
    )
