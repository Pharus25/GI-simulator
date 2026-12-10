"""芭芭拉的时间相关特例：重击前摇缩短、二命战技减冷却、突破四吃球延长、一命定时回能、周期治疗与自身附着。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent, StateEvent
from .definition import (A4_EXTENSION_SECONDS, A4_MAX_EXTENSIONS, C1_ENERGY, C1_INITIAL_DELAY_FRAMES,
                         C1_INTERVAL_SECONDS, C1_NAME, C2_COOLDOWN_REDUCTION, CHARGE_WINDUP_FRAMES, CHARACTER_ID,
                         SELF_AURA_FRAMES, SKILL_DURATION_EXTRA_FRAMES)
from .mechanics import EXPIRY_KEYS, expire_in_place, record_rule

ID = CHARACTER_ID


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def adjust_timing(ctx, key, previous, timing, origins):
    if key == "charged_attack" and previous == "normal":
        # gcsim：普攻衔接重击省去 14 帧前摇。
        if origins.get("duration_frames") == "builtin":
            timing.duration_frames -= CHARGE_WINDUP_FRAMES
        if origins.get("hit_frames") == "builtin":
            timing.hit_frames = [f - CHARGE_WINDUP_FRAMES for f in timing.hit_frames]
        for t in list(timing.transition_frames):
            if origins.get(f"transition_frames.{t}") == "builtin":
                timing.transition_frames[t] -= CHARGE_WINDUP_FRAMES
    elif key == "skill" and _cons(ctx) >= 2 and timing.cooldown_frames:
        # 二命：战技冷却时间降低 15%。
        if origins.get("cooldown_frames") == "builtin":
            timing.cooldown_frames = float(round(timing.cooldown_frames * (100 - C2_COOLDOWN_REDUCTION) / 100))


def initialize(ctx, provided):
    if _cons(ctx) < 1:
        return
    interval = C1_INTERVAL_SECONDS * 60

    def tick_c1():
        ctx.run_effects(ActionEffects(energy_events=[
            EnergyEvent(kind="direct_energy", source_id=ID, target_id=ID, amount=C1_ENERGY, reason=C1_NAME)
        ]), C1_NAME)
        record_rule("c1", True, "一命定时恢复元素能量", energy=C1_ENERGY)
        ctx.schedule(ctx.frame + interval, tick_c1)

    ctx.schedule(C1_INITIAL_DELAY_FRAMES + interval, tick_c1)


def sample_cast(ctx, execution):
    if getattr(execution.action, "key", "") == "self_tick":
        # gcsim：歌声之环每 5 秒为当前场上角色施加 0.3 秒（18 帧）自身水附着。
        ctx.apply_self_aura("hydro", SELF_AURA_FRAMES)


def _extend_period(ctx, key, frames):
    period = ctx.get_period(key)
    if period is None:
        return
    period["end"] += frames
    ctx.schedule(period["end"], lambda: ctx.expire_period(key, period), priority=2)


def configure_period(ctx, execution, effect, period):
    if effect.effect_id in ("barbara.self_tick", "barbara.melody_tick"):
        # 战技在第 3 帧开启持续 15 秒，以施放帧为起点时结束帧为 start + 903，使第 903 帧的一跳仍可结算。
        extra = SKILL_DURATION_EXTRA_FRAMES - (ctx.frame - execution.start)
        if extra > 0:
            ctx.schedule(ctx.frame, lambda k=effect.effect_id, f=extra: _extend_period(ctx, k, f), priority=0)


def on_particles(ctx, count, element):
    """突破四：当前场上角色获得元素晶球或元素微粒时，延长歌声之环持续时间 1 秒，至多 5 秒。"""
    state = ctx.state
    if ctx.member.character.ascension < 4 or state is None or not state.melody_loop_active:
        return
    if state.a4_extensions >= A4_MAX_EXTENSIONS:
        return
    state.a4_extensions += 1
    extend_frames = round(A4_EXTENSION_SECONDS * 60)
    ctx.state_event(StateEvent(source_id=ID, key="barbara.melody_loop", operation="extend",
                               duration=A4_EXTENSION_SECONDS))
    _extend_period(ctx, "barbara.self_tick", extend_frames)
    _extend_period(ctx, "barbara.melody_tick", extend_frames)
    record_rule("a4", True, "突破四延长歌声之环持续时间", extensions=state.a4_extensions)


def expire_state(ctx, key, target):
    name = key.removeprefix("barbara.")
    if not key.startswith("barbara.") or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(
        normal_count=4,
        adjust_timing=adjust_timing,
        initialize=initialize,
        sample_cast=sample_cast,
        configure_period=configure_period,
        on_particles=on_particles,
        expire_state=expire_state,
    )
