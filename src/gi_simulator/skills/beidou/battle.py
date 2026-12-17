"""北斗的时间相关特例：
- 捉浪命中按受击次数产 2/3/4 颗雷元素微粒（0.4 秒冷却）；
- 斫雷第 0 帧锁定闪雷面板（早于一命护盾），初段第 28 帧实时结算；
- 雷兽之盾持续期间监听当前场上角色普攻/重击命中，1 秒内置冷却、1 帧后以锁定面板释放闪雷；
- 突破四满反 10 秒 15% 攻击速度（按 gcsim 为常驻 StatMod）；
- 四命普通攻击追加 1 帧延迟的额外雷元素伤害（触发当帧锁面板）；
- 六命自第 30 帧起每 30 帧刷新 1.5 秒雷元素减抗至第 900 帧（第 28 帧初段不享受）。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A4_ATTACK_SPEED,
    BURST_LIGHTNING_DELAY_FRAMES,
    BURST_LIGHTNING_ICD_FRAMES,
    C4_DELAY_FRAMES,
    C6_CHECK_END_FRAME,
    C6_CHECK_FIRST_FRAME,
    C6_CHECK_INTERVAL_FRAMES,
    C6_NAME,
    C6_SHRED_DURATION,
    CHARACTER_ID,
    SKILL_BASE_PARTICLES,
    SKILL_MAX_COUNTER,
    SKILL_PARAMS,
    SKILL_PARTICLE_ICD_FRAMES,
)
from .mechanics import (
    EXPIRY_KEYS,
    c6_applied_effect,
    expire_in_place,
    parse_skill_counter,
    record_rule,
)

ACTION_PARAMS = {
    "skill": SKILL_PARAMS,
    "skill_hold": SKILL_PARAMS,
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter() -> BattleAdapter:
    # 每场战斗独立保存闪雷的锁面板快照（在斫雷施放第 0 帧冻结，早于一命护盾生成）。
    burst_snapshot = {"snap": None}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def sample_cast(ctx, execution):
        key = getattr(execution.action, "key", "")
        if key != "burst":
            return
        frozen = capture_stat_snapshot(ctx.world, ctx.index)
        burst_snapshot["snap"] = frozen
        ctx.log("stat_snapshot", action="lightning", buffs=[entry.buff.name for entry in frozen.buffs])

        if _cons(ctx) >= 6:
            cast_frame = execution.start
            version = ctx.version("beidou.c6")

            def apply_c6(offset: int):
                if not ctx.current("beidou.c6", version):
                    return
                ctx.run_effects(
                    ActionEffects(applied_effects=[c6_applied_effect(C6_SHRED_DURATION)]),
                    C6_NAME,
                )
                record_rule("c6", True, f"{C6_NAME}：刷新敌人 15% 雷元素抗性降低", duration=C6_SHRED_DURATION)
                next_offset = offset + C6_CHECK_INTERVAL_FRAMES
                if next_offset <= C6_CHECK_END_FRAME:
                    ctx.schedule(cast_frame + next_offset, lambda o=next_offset: apply_c6(o))

            ctx.schedule(
                cast_frame + C6_CHECK_FIRST_FRAME,
                lambda: apply_c6(C6_CHECK_FIRST_FRAME),
            )

    def resolved(ctx, execution, skill):
        source = getattr(skill, "source", None)
        if source is None or source.character_id != CHARACTER_ID or source.key != "skill_base":
            return
        if not ctx.ready("beidou.particle_icd"):
            return
        ctx.gate("beidou.particle_icd", SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
        action_key = getattr(execution.action, "key", "skill")
        params = getattr(execution.action, "params", None) or {}
        default_counter = SKILL_MAX_COUNTER if action_key == "skill_hold" else 0
        counter = parse_skill_counter(params, default=default_counter)
        ctx.particles(SKILL_BASE_PARTICLES + counter, "electro")

    def observe_hit(ctx, execution, skill):
        state = ctx.state
        if state is None or not state.burst_active:
            return
        if execution.actor != ctx.active_id:
            return
        if skill.damage_type not in ("normal", "charged"):
            return
        if not ctx.ready("beidou.burst_icd"):
            return
        ctx.gate("beidou.burst_icd", BURST_LIGHTNING_ICD_FRAMES, inclusive=True)
        snap = burst_snapshot["snap"]
        ctx.schedule(
            ctx.frame + BURST_LIGHTNING_DELAY_FRAMES,
            lambda s=snap: ctx.start_action("lightning", snapshot=s),
        )
        record_rule("lightning", True, "雷兽之盾触发闪雷", actor=execution.actor, damage_type=skill.damage_type)

    def attack_speed(ctx):
        state = ctx.state
        if state is not None and state.a4_active and ctx.member.character.ascension >= 4:
            return A4_ATTACK_SPEED
        return 0.0

    def followup_delay(ctx, followup, ordinal):
        source = getattr(followup.skill, "source", None)
        if getattr(source, "key", "") == "c4_electro":
            return C4_DELAY_FRAMES
        return None

    def expire_state(ctx, key, target):
        name = key.removeprefix("beidou.")
        if not key.startswith("beidou.") or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        action_params=ACTION_PARAMS,
        initialize=initialize,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        attack_speed=attack_speed,
        followup_delay=followup_delay,
        expire_state=expire_state,
    )
