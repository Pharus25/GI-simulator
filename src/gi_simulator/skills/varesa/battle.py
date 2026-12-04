"""瓦雷莎的时间相关特例：炽热激情动作映射、夜魂值产耗、逐击快速重击、高/低空下落与仙力助推、大火山崩落与产球。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.events import StateEvent
from gi_simulator.skills.xianyun.models import adeptal_airborne
from .definition import (
    A4_DURATION_FRAMES,
    A4_MAX_STACKS,
    BURST_NIGHTSOUL_DELAY,
    FAST_CHARGE_HITMARK,
    FAST_CHARGE_PLUNGE_SKIP,
    FAST_FIERY_CHARGE_PLUNGE_SKIP,
    NIGHTSOUL_MAX,
    PLUNGE_COLLISION_FRAME,
    PLUNGE_CONSUME_DELAY,
    PLUNGE_PARAMS,
    SKILL_CHARGES,
    SKILL_NIGHTSOUL,
    SKILL_NIGHTSOUL_DELAY,
    SKILL_PARTICLE_COUNTS,
    XIANYUN_PLUNGE_TIMINGS,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    consume_all_nightsoul,
    enter_blessing,
    exit_blessing,
    expire_in_place,
    gain_nightsoul,
    generate_plunge_nightsoul,
    plunge_collision_enabled,
)

TALENT_CATEGORIES = {
    "fiery_normal_attack_1": "normal",
    "fiery_normal_attack_2": "normal",
    "fiery_normal_attack_3": "normal",
    "fiery_charged_attack": "normal",
    "fiery_plunge_collision": "normal",
    "fiery_low_plunge": "normal",
    "fiery_high_plunge": "normal",
    "fiery_skill": "skill",
    "fiery_skill_free": "skill",
    "fiery_burst": "burst",
    "burst_kablam": "burst",
}

ACTION_PARAMS = {
    "low_plunge": PLUNGE_PARAMS,
    "high_plunge": PLUNGE_PARAMS,
    "fiery_low_plunge": PLUNGE_PARAMS,
    "fiery_high_plunge": PLUNGE_PARAMS,
}

COOLDOWN_KEYS = {
    "fiery_skill_free": "fiery_skill_free",
    "burst_kablam": "burst_kablam",
}

TIMED_STATE_KEYS = ("blessing", "follow_up", "rainbow_crash", "apex_drive", "c4_plunge_buff")

FIERY_MAP = {
    "normal_attack_1": "fiery_normal_attack_1",
    "normal_attack_2": "fiery_normal_attack_2",
    "normal_attack_3": "fiery_normal_attack_3",
    "charged_attack": "fiery_charged_attack",
    "plunge_collision": "fiery_plunge_collision",
    "low_plunge": "fiery_low_plunge",
    "high_plunge": "fiery_high_plunge",
}


def resolve_action(state, key: str) -> str:
    if state is None:
        return key
    effective_blessing = state.blessing and not (state.exit_ns and not (key == "burst" and not state.apex_drive))
    if state.follow_up and key.startswith("normal_attack_"):
        return "fiery_charged_attack" if effective_blessing else "charged_attack"
    if key == "skill":
        if effective_blessing:
            return "fiery_skill_free" if state.free_skill else "fiery_skill"
        return "skill"
    if key == "burst":
        if state.apex_drive:
            return "burst_kablam"
        return "fiery_burst" if effective_blessing else "burst"
    if effective_blessing and key in FIERY_MAP:
        return FIERY_MAP[key]
    return key


def coordinated_variant(state) -> str | None:
    if state is not None and state.blessing:
        return "blessing"
    return None


def battle_adapter() -> BattleAdapter:
    particles_eligible = False
    a4_tokens: list[int] = []
    a4_seq = 0

    def run(ctx, effects: ActionEffects, name: str) -> None:
        if effects.emitted_events or effects.state_events or effects.energy_events:
            ctx.run_effects(effects, name)

    def clear_exit_ns(ctx) -> None:
        if ctx.state is None or not ctx.state.exit_ns:
            return
        exit_blessing(ctx.state)
        ctx.version("blessing")
        ctx.state_event(StateEvent(source_id=ID, key="varesa.blessing", operation="clear"))

    def initialize(ctx, supplied) -> None:
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def charges(ctx, key: str) -> int:
        if key == "skill":
            return SKILL_CHARGES
        return 1

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        state = ctx.state
        if state is not None and state.exit_ns and key not in ("burst", "fiery_burst"):
            clear_exit_ns(ctx)

        if key in ("fiery_normal_attack_1", "fiery_normal_attack_2", "fiery_normal_attack_3"):
            if previous != "normal":
                windup = 4.0 if previous == "burst" else 6.0
                if origins.get("hit_frames") == "builtin":
                    timing.hit_frames = [max(0.0, f - windup) for f in timing.hit_frames]
                if origins.get("duration_frames") == "builtin":
                    timing.duration_frames = max(0.0, timing.duration_frames - windup)
                for target, value in list(timing.transition_frames.items()):
                    if origins.get(f"transition_frames.{target}") == "builtin":
                        timing.transition_frames[target] = max(0.0, value - windup)

        elif key in ("charged_attack", "fiery_charged_attack"):
            if state is not None and state.follow_up:
                if origins.get("hit_frames") == "builtin":
                    timing.hit_frames = [FAST_CHARGE_HITMARK]
                if origins.get("transition_frames.high_plunge") in (None, "builtin"):
                    skip = FAST_FIERY_CHARGE_PLUNGE_SKIP if key == "fiery_charged_attack" else FAST_CHARGE_PLUNGE_SKIP
                    base = timing.transition_frames.get("high_plunge", timing.duration_frames)
                    timing.transition_frames["high_plunge"] = max(0.0, base - skip)

        elif key in ("high_plunge", "fiery_high_plunge"):
            airborne = adeptal_airborne(ctx.world)
            if previous != "charged" and not airborne:
                raise ValueError("high_plunge can only be used after charged_attack or while airborne")
            if previous != "charged" and airborne:
                duration, transitions, hit = XIANYUN_PLUNGE_TIMINGS[key]
                if origins.get("duration_frames") == "builtin":
                    timing.duration_frames = duration
                for target in set(timing.transition_frames) | set(transitions):
                    if origins.get(f"transition_frames.{target}") in (None, "builtin"):
                        if target in transitions:
                            timing.transition_frames[target] = transitions[target]
                        else:
                            timing.transition_frames.pop(target, None)
                if origins.get("hit_frames") == "builtin":
                    timing.hit_frames = [hit]
            if plunge_collision_enabled(ctx.action_params) and origins.get("hit_frames") == "builtin":
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [float(PLUNGE_COLLISION_FRAME), plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0, icd_frames=0.0),
                    1: AttachmentConfig(aura_units=1.0, icd_frames=0.0, blunt=True),
                }

        elif key in ("low_plunge", "fiery_low_plunge"):
            if not adeptal_airborne(ctx.world):
                raise ValueError("low_plunge can only be used while airborne")
            if plunge_collision_enabled(ctx.action_params) and origins.get("hit_frames") == "builtin":
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [float(PLUNGE_COLLISION_FRAME), plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0, icd_frames=0.0),
                    1: AttachmentConfig(aura_units=1.0, icd_frames=0.0, blunt=True),
                }

    def sample_cast(ctx, execution) -> None:
        nonlocal particles_eligible
        key = getattr(execution.action, "key", "")

        if key in ("skill", "fiery_skill", "fiery_skill_free"):
            particles_eligible = key != "fiery_skill_free"
            ctx.schedule(
                execution.start + SKILL_NIGHTSOUL_DELAY,
                lambda: ctx.state is not None and gain_nightsoul(ctx.state, SKILL_NIGHTSOUL),
            )

        elif key in ("low_plunge", "high_plunge"):
            hitmark = int(execution.timing.hit_frames[-1])

            def on_plunge_ns():
                if ctx.state is None:
                    return
                effects = ActionEffects()
                generate_plunge_nightsoul(ctx.state, effects)
                run(ctx, effects, "下落夜魂")

            ctx.schedule(execution.start + hitmark, on_plunge_ns)

        elif key in ("fiery_low_plunge", "fiery_high_plunge"):
            def consume_ns():
                if ctx.state is None:
                    return
                effects = ActionEffects()
                consume_all_nightsoul(ctx.state, effects)
                run(ctx, effects, "炽热激情下落消耗夜魂")

            ctx.schedule(execution.start + PLUNGE_CONSUME_DELAY, consume_ns)
            if ctx.state is not None:
                ctx.state.exit_ns = True
            if ctx.next_category != "burst" or (ctx.state is not None and ctx.state.apex_drive):
                release = int(execution.timing.transition_frames.get(ctx.next_category, execution.timing.duration_frames))
                ctx.schedule(execution.start + release, lambda: clear_exit_ns(ctx))

        elif key in ("burst", "fiery_burst"):
            def on_burst_ns():
                if ctx.state is None:
                    return
                effects = ActionEffects()
                ctx.state.nightsoul = NIGHTSOUL_MAX
                generate_plunge_nightsoul(ctx.state, effects)
                run(ctx, effects, "闪烈降临夜魂")

            ctx.schedule(execution.start + BURST_NIGHTSOUL_DELAY, on_burst_ns)

        elif key == "burst_kablam":
            if ctx.state is not None and ctx.state.exit_ns and ctx.next_category != "burst":
                release = int(execution.timing.transition_frames.get(ctx.next_category, execution.timing.duration_frames))
                ctx.schedule(execution.start + release, lambda: clear_exit_ns(ctx))

    def resolved(ctx, execution, skill) -> None:
        nonlocal particles_eligible
        source = skill.source
        if source is None or source.character_id != ID:
            return
        if source.key in ("skill_rush", "fiery_skill_rush") and particles_eligible:
            particles_eligible = False
            count = SKILL_PARTICLE_COUNTS[ctx.random() < 0.5]
            ctx.particles(count, "electro")

    def state_event(ctx, event) -> bool:
        nonlocal a4_seq
        if event.source_id != ID or not event.key.startswith("varesa."):
            return False
        name = event.key.removeprefix("varesa.")
        if name == "a4":
            if event.operation == "clear":
                a4_tokens.clear()
                if ctx.state is not None:
                    ctx.state.a4_stacks = 0
                return True
            if event.operation == "refresh":
                a4_seq += 1
                token = a4_seq
                if len(a4_tokens) >= A4_MAX_STACKS:
                    a4_tokens.pop(0)
                a4_tokens.append(token)
                if ctx.state is not None:
                    ctx.state.a4_stacks = len(a4_tokens)

                def expire_a4(tok=token):
                    if tok not in a4_tokens:
                        return
                    a4_tokens.remove(tok)
                    if ctx.state is not None:
                        ctx.state.a4_stacks = len(a4_tokens)
                    ctx.log("state_expire", key="varesa.a4", target_id=ctx.owner)

                ctx.schedule(ctx.frame + A4_DURATION_FRAMES, expire_a4, priority=0)
                return True
            return False

        if name not in TIMED_STATE_KEYS:
            return False
        if event.operation == "clear":
            ctx.version(name)
            return True
        if event.operation == "refresh":
            version = ctx.version(name)
            dur_frames = round((event.duration or 0.0) * 60)

            def expire(v=version, n=name):
                if not ctx.current(n, v):
                    return
                expire_in_place(ctx.world, n)
                ctx.log("state_expire", key=f"varesa.{n}", target_id=ctx.owner)

            ctx.schedule(ctx.frame + dur_frames, expire, priority=0)
            return True
        return False

    def expire_state(ctx, key, target) -> bool:
        name = key.removeprefix("varesa.")
        if not key.startswith("varesa.") or name not in EXPIRY_KEYS:
            return False
        return expire_in_place(ctx.world, name)

    def before_switch(ctx) -> None:
        if ctx.state is not None and ctx.state.exit_ns and ctx.active_id == ctx.owner:
            clear_exit_ns(ctx)

    return BattleAdapter(
        normal_count=3,
        talent_categories=TALENT_CATEGORIES,
        action_params=ACTION_PARAMS,
        cooldown_keys=COOLDOWN_KEYS,
        resolve_action=resolve_action,
        coordinated_variant=coordinated_variant,
        initialize=initialize,
        charges=charges,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        state_event=state_event,
        expire_state=expire_state,
        before_switch=before_switch,
    )
