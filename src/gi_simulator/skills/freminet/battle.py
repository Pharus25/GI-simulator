"""菲米尼的时间相关特例：灵息之刺延迟、霜寒延迟、产球限频、爆发重置与减冷却、退场解除潜猎模式。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from .definition import (
    A1_COOLDOWN_REDUCTION_FRAMES,
    BURST_NAME,
    FROST_DELAY_FRAMES,
    NORMAL_HITMARKS,
    SKILL_PARTICLE_GATE_FRAMES,
    SKILL_PARTICLES,
    SKILL_PARTICLES_BURST,
    SPIRITBREATH_DELAY_FRAMES,
    SPIRITBREATH_GATE_FRAMES,
    STALKING_SKILL_CD_REDUCTION,
    STALKING_TERM,
)
from .mechanics import expire_in_place, record_rule
from .models import FreminetInputs

TALENT_CATEGORIES = {
    "shattering_pressure": "skill",
    "pers_frost": "skill",
    "spiritbreath_thorn": "skill",
}

COOLDOWN_KEYS = {
    "shattering_pressure": "shattering_pressure",
    "pers_frost": "pers_frost",
    "spiritbreath_thorn": "spiritbreath_thorn",
}


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, "key", "") or (act.source.key if getattr(act, "source", None) else "")


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def resolve_action(state, key):
        if state is not None and state.pers_time:
            if key == "skill":
                return "shattering_pressure"
            if key.startswith("normal_attack_") and state.skill_stacks >= 4:
                return "shattering_pressure"
        return key

    def timing_key(state, key):
        if key == "shattering_pressure":
            stacks = 0 if state is None else state.skill_stacks
            if stacks == 0:
                return "shattering_pressure_lv0"
            if stacks >= 4:
                return "shattering_pressure_lv4"
            return "shattering_pressure_lv1_3"
        return key

    def party_cooldown_reduction(ctx, actor, cooldown_key):
        if (
            actor == ctx.owner
            and cooldown_key == "skill"
            and ctx.state is not None
            and ctx.state.stalking
        ):
            return STALKING_SKILL_CD_REDUCTION
        return 0.0

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        if key == "shattering_pressure":
            ctx.set_normal_step(0)
            damages = execution.effects.damages
            is_lv4 = (
                len(damages) == 1
                and getattr(damages[0].source, "key", None) == "skill_pressure_lv4_phys"
            )
            if not is_lv4 and ctx.member.character.ascension >= 1:
                ctx.reduce_cooldown("skill", A1_COOLDOWN_REDUCTION_FRAMES)
        elif key == "skill":
            if ctx.ready("spiritbreath"):
                ctx.gate("spiritbreath", SPIRITBREATH_GATE_FRAMES, inclusive=True)
                ctx.schedule(
                    execution.start + SPIRITBREATH_DELAY_FRAMES,
                    lambda: ctx.start_action("spiritbreath_thorn"),
                )
        elif key in NORMAL_HITMARKS:
            if ctx.state is not None and ctx.state.pers_time:
                delay = NORMAL_HITMARKS[key] + FROST_DELAY_FRAMES[key]
                # gcsim 在普攻出手时决定霜寒倍率，之后潜猎模式到期不影响这一次。
                inputs = {ctx.owner: FreminetInputs(frost_stalking=ctx.state.stalking)}
                ctx.schedule(
                    execution.start + delay,
                    lambda: ctx.start_action("pers_frost", inputs=inputs),
                )
        elif key == "burst":
            ctx.reset_cooldown("skill")

    def resolved(ctx, execution, skill):
        source_key = skill.source.key if getattr(skill, "source", None) is not None else ""
        if source_key == "skill_upward_thrust" and ctx.ready("particle_thrust"):
            ctx.gate("particle_thrust", SKILL_PARTICLE_GATE_FRAMES, inclusive=True)
            count = SKILL_PARTICLES_BURST if (ctx.state and ctx.state.stalking) else SKILL_PARTICLES
            ctx.particles(count, "cryo")
        elif source_key == "skill_pressure_lv4_phys" and ctx.ready("particle_lv4"):
            ctx.gate("particle_lv4", SKILL_PARTICLE_GATE_FRAMES, inclusive=True)
            count = SKILL_PARTICLES_BURST if (ctx.state and ctx.state.stalking) else SKILL_PARTICLES
            ctx.particles(count, "cryo")

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.stalking:
            ctx.state.stalking = False
            ctx.invalidate_state("freminet.stalking")
            ctx.log("state_expire", key="freminet.stalking", target_id=None, reason="switch")
            record_rule("burst.stalking_exit", True, f"{BURST_NAME}：退场解除{STALKING_TERM}")

    def state_event(ctx, event):
        if event.key == "freminet.c4_c6_icd" and event.duration is not None:
            # gcsim internal/characters/freminet/cons.go:73,77（AddStatus 18 帧 + StatusIsActive）：
            # 到期当帧仍处于冷却，与显式模式共用 StateEvent，故在到期帧 +1 帧（priority=0）清除。
            version = ctx.version(event.key)

            def expire_icd():
                if ctx.current(event.key, version):
                    expire_state(ctx, event.key, None)

            ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + 1, expire_icd, priority=0)
            return True
        return False

    def expire_state(ctx, key, target):
        return expire_in_place(ctx.state, key)

    return BattleAdapter(
        normal_count=4,
        talent_categories=TALENT_CATEGORIES,
        cooldown_keys=COOLDOWN_KEYS,
        resolve_action=resolve_action,
        timing_key=timing_key,
        party_cooldown_reduction=party_cooldown_reduction,
        initialize=initialize,
        sample_cast=sample_cast,
        resolved=resolved,
        before_switch=before_switch,
        state_event=state_event,
        expire_state=expire_state,
    )
