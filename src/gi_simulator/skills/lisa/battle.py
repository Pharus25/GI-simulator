"""丽莎的时间相关特例：重击前摇缩短、长按参数、一命延迟回能与六命登场满层引雷。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import load_battle_timings
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from .definition import (
    C1_DELAY_FRAMES,
    C1_ENERGY_PER_TARGET,
    C1_NAME,
    C6_COOLDOWN_FRAMES,
    CHARGE_WINDUP_FRAMES,
    CHARACTER_ID,
    MAX_CONDUCTIVE_STACKS,
    SKILL_PARAMS,
)
from .mechanics import record_rule

ID = CHARACTER_ID


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _apply_skill_hold_timing(timing, origins) -> None:
    hold_timing = load_battle_timings().actions["lisa.skill_hold"]
    for field in (
        "duration_frames", "hit_frames", "cooldown_frames", "cooldown_start_frame",
        "aura_units", "icd_frames", "icd_group", "particle_frame", "particle_count",
        "particle_delay_frames", "effect_frame", "persist_hits",
    ):
        if origins.get(field) == "builtin":
            value = getattr(hold_timing, field)
            setattr(timing, field, list(value) if isinstance(value, list) else value)
    for target, frame in hold_timing.transition_frames.items():
        if origins.get(f"transition_frames.{target}") == "builtin":
            timing.transition_frames[target] = frame


def battle_adapter() -> BattleAdapter:
    last_skill_hold = False

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        nonlocal last_skill_hold
        params = ctx.action_params
        is_hold = key == "skill_hold" or (key == "skill" and bool(params.get("hold", 0)))
        if key == "skill" and is_hold:
            _apply_skill_hold_timing(timing, origins)
        elif key == "charged_attack" and (previous == "normal" or (previous == "skill" and last_skill_hold)):
            # gcsim：普攻或长按战技衔接重击省去 14 帧前摇。
            if origins.get("duration_frames") == "builtin":
                timing.duration_frames -= CHARGE_WINDUP_FRAMES
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [f - CHARGE_WINDUP_FRAMES for f in timing.hit_frames]
            for t in list(timing.transition_frames):
                if origins.get(f"transition_frames.{t}") == "builtin":
                    timing.transition_frames[t] -= CHARGE_WINDUP_FRAMES
        last_skill_hold = is_hold

    def resolved(ctx, execution, skill):
        source = getattr(skill, "source", None)
        source_key = getattr(source, "key", "") if source is not None else ""
        if source_key.startswith("skill_hold_") and _cons(ctx) >= 1:
            # gcsim：一命在长按战技命中后 0.4 秒（24 帧）恢复 2 点能量。
            def grant_c1():
                ctx.run_effects(ActionEffects(energy_events=[
                    EnergyEvent(kind="direct_energy", source_id=ID, target_id=ID,
                                amount=C1_ENERGY_PER_TARGET, reason=C1_NAME)
                ]), C1_NAME)
                record_rule("c1", True, f"{C1_NAME}：长按命中恢复能量", energy=C1_ENERGY_PER_TARGET)

            ctx.schedule(ctx.frame + C1_DELAY_FRAMES, grant_c1)

    def after_switch(ctx):
        if _cons(ctx) < 6 or ctx.state is None:
            return
        if ctx.ready("c6"):
            ctx.gate("c6", C6_COOLDOWN_FRAMES, inclusive=False)
            ctx.state.conductive_stacks = MAX_CONDUCTIVE_STACKS
            record_rule("c6", True, "六命登场施加满层引雷", stacks=MAX_CONDUCTIVE_STACKS)

    return BattleAdapter(
        normal_count=4,
        action_params={"skill": SKILL_PARAMS},
        initialize=initialize,
        adjust_timing=adjust_timing,
        resolved=resolved,
        after_switch=after_switch,
    )
