"""烟绯的时间相关特例：
- 普攻投射物默认 10 帧飞行（支持 travel 参数），出手帧锁面板，命中时获得 1 枚丹火印；
- 重击紧接其他动作（非待机、非切人首动）时缩短 16 帧前摇；
- 战技第 0 帧锁面板、第 32 帧命中产 3 颗火元素微粒（0.2 秒内置冷却）并获得满层丹火印；
- 爆发第 0 帧锁面板、第 24 帧命中获得满层丹火印，之后每 60 帧（至第 900 帧）补 1 枚丹火印；
- 突破四重击暴击 10 帧后追加法兽灼眼；
- 退场时清除丹火印、关闭「灼灼」并停止爆发周期补印。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (
    A4_DELAY_FRAMES,
    BASE_MAX_SEALS,
    BURST_SEAL_INTERVAL_FRAMES,
    BURST_SEAL_LAST_FRAME,
    C6_EXTRA_SEALS,
    CHARGE_WINDUP_FRAMES,
    CHARACTER_ID,
    NORMAL_HITMARKS,
    SCARLET_BRILLIANCE_NAME,
    SEAL_DURATION,
    SEAL_NAME,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_PARTICLES,
    TRAVEL_PARAMS,
)
from .mechanics import (
    EXPIRY_KEYS,
    NORMALS,
    expire_in_place,
    parse_travel,
    record_rule,
)

FOREGROUND_ACTIONS = frozenset(
    (*NORMALS, "charged_attack", "plunge_collision", "low_plunge", "high_plunge", "skill", "burst", "dash", "jump")
)
ACTION_PARAMS = {
    "normal_attack_1": TRAVEL_PARAMS,
    "normal_attack_2": TRAVEL_PARAMS,
    "normal_attack_3": TRAVEL_PARAMS,
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _max_seals(ctx) -> int:
    return BASE_MAX_SEALS + (C6_EXTRA_SEALS if _cons(ctx) >= 6 else 0)


def battle_adapter() -> BattleAdapter:
    swapped = False

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def is_continuous_from_prev(ctx) -> bool:
        if swapped:
            return False
        fg = ctx.foreground
        if fg is None or fg.actor != ctx.owner or ctx.frame > fg.end:
            return False
        return True

    def adjust_timing(ctx, key, previous, timing, origins):
        nonlocal swapped
        continuous = is_continuous_from_prev(ctx)
        if key in FOREGROUND_ACTIONS or key.startswith("walk_"):
            swapped = False

        if key in NORMALS:
            travel = parse_travel(ctx.action_params)
            release = NORMAL_HITMARKS[key]
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [float(release + travel)]
                if origins.get("snapshot_frame") is None:
                    timing.snapshot_frame = float(release)
        elif key == "charged_attack" and continuous:
            if origins.get("duration_frames") == "builtin":
                timing.duration_frames -= CHARGE_WINDUP_FRAMES
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [h - CHARGE_WINDUP_FRAMES for h in timing.hit_frames]
            for t in list(timing.transition_frames):
                if origins.get(f"transition_frames.{t}") == "builtin":
                    timing.transition_frames[t] -= CHARGE_WINDUP_FRAMES

    def sample_cast(ctx, execution):
        if getattr(execution.action, "key", "") != "burst":
            return
        cast_frame = execution.start
        version = ctx.version("yanfei.burst_seals")

        def tick_seal(offset: int):
            if not ctx.current("yanfei.burst_seals", version):
                return
            state = ctx.state
            if state is None or not state.burst_active:
                return
            cap = _max_seals(ctx)
            state.seal_count = min(cap, state.seal_count + 1)
            ctx.state_event(
                StateEvent(source_id=CHARACTER_ID, key="yanfei.seals", operation="refresh", duration=SEAL_DURATION)
            )
            record_rule(
                "burst",
                True,
                f"{SCARLET_BRILLIANCE_NAME}：周期赋予 1 枚{SEAL_NAME}（{state.seal_count}/{cap}）",
                seals=state.seal_count,
            )
            next_offset = offset + BURST_SEAL_INTERVAL_FRAMES
            if next_offset <= BURST_SEAL_LAST_FRAME:
                ctx.schedule(cast_frame + next_offset, lambda o=next_offset: tick_seal(o))

        ctx.schedule(
            cast_frame + BURST_SEAL_INTERVAL_FRAMES,
            lambda: tick_seal(BURST_SEAL_INTERVAL_FRAMES),
        )

    def resolved(ctx, execution, skill):
        source = getattr(skill, "source", None)
        if source is None or source.character_id != CHARACTER_ID:
            return
        if source.key == "skill" and ctx.ready("yanfei.particle_icd"):
            ctx.gate("yanfei.particle_icd", SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
            ctx.particles(SKILL_PARTICLES, "pyro")

    def followup_delay(ctx, followup, index):
        source = getattr(followup.skill, "source", None)
        if source is not None and source.character_id == CHARACTER_ID and source.key == "a4_blazing_eye":
            return A4_DELAY_FRAMES
        return None

    def before_switch(ctx):
        nonlocal swapped
        swapped = True
        state = ctx.state
        if state is not None:
            state.seal_count = 0
            state.burst_active = False
        ctx.invalidate_state("yanfei.seals")
        ctx.invalidate_state("yanfei.burst")
        ctx.version("yanfei.burst_seals")

    def expire_state(ctx, key, target):
        name = key.removeprefix("yanfei.")
        if not key.startswith("yanfei.") or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=3,
        action_params=ACTION_PARAMS,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        followup_delay=followup_delay,
        before_switch=before_switch,
        expire_state=expire_state,
    )
