"""诺艾尔的时间相关特例：
- 重击前摇缩短（N3/连续旋转/下落/冲刺）与参数（final/no_limit）；
- 大扫除期间普攻与重击无附着冷却（ICDTagNone）；
- 护心铠期间普攻/重击命中按战斗 RNG 抽样触发全队治疗；
- 突破四：普攻或重击每命中 4 次减少护心铠 1 秒冷却（0.1 秒限频）；
- 四命护心铠结束/击破/覆盖时的 0 延迟爆炸追击。
"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (
    A4_CD_REDUCTION_FRAMES,
    A4_HIT_COUNT,
    A4_ICD_FRAMES,
    BURST_PARAMS,
    CHARGE_BASE_WINDUP,
    CHARGE_FINAL_DELAY,
    CHARGE_FINAL_DURATION,
    CHARGE_FINAL_HITMARK,
    CHARGE_FINAL_TRANSITIONS,
    CHARGE_SPIN_HITMARK,
    CHARGE_WINDUP_REDUCTIONS,
    CHARGED_PARAMS,
    CHARACTER_ID,
)
from .mechanics import (
    EXPIRY_KEYS,
    expire_in_place,
    heal_probability,
    parse_burst_extend,
    parse_charged_params,
    record_rule,
)
from .models import NoelleHitInputs

ID = CHARACTER_ID
ACTION_PARAMS = {
    "charged_attack": CHARGED_PARAMS,
    "burst": BURST_PARAMS,
}


def _charged_windup(previous: str | None, last_normal_step: int, ca_spinning: bool) -> int:
    if ca_spinning and previous == "charged":
        return 0
    windup = CHARGE_BASE_WINDUP
    if previous == "normal" and last_normal_step == 3:
        windup -= CHARGE_WINDUP_REDUCTIONS["normal_3"]
    elif previous == "charged":
        windup -= CHARGE_WINDUP_REDUCTIONS["charged"]
    elif previous == "plunge":
        windup -= CHARGE_WINDUP_REDUCTIONS["plunge"]
    elif previous == "dash":
        windup -= CHARGE_WINDUP_REDUCTIONS["dash"]
    return windup


def battle_adapter() -> BattleAdapter:
    runtime = {"last_normal": 0, "ca_spin_end": -1}

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        if key in ("normal_attack_1", "normal_attack_2", "normal_attack_3", "normal_attack_4", "charged_attack"):
            if state is not None and state.burst_active:
                # gcsim：大扫除期间普攻与重击无附着冷却（ICDTagNone）。
                timing.icd_frames = 0.0

        if key != "charged_attack":
            return

        final, _ = parse_charged_params(ctx.action_params)
        spinning = previous == "charged" and ctx.frame <= runtime["ca_spin_end"]
        windup = _charged_windup(previous, runtime["last_normal"], spinning)

        if final:
            trans = CHARGE_FINAL_DELAY if spinning else 0
            hitmark = trans + CHARGE_FINAL_HITMARK
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [float(windup + hitmark)]
            if origins.get("duration_frames") == "builtin":
                timing.duration_frames = float(windup + trans + CHARGE_FINAL_DURATION)
            for t, val in CHARGE_FINAL_TRANSITIONS.items():
                if origins.get(f"transition_frames.{t}") == "builtin":
                    timing.transition_frames[t] = float(windup + (hitmark if val == 0 else trans + val))
        else:
            spin = CHARGE_SPIN_HITMARK
            trans = CHARGE_FINAL_DELAY
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [
                    float(windup + spin),
                    float(windup + spin + trans + CHARGE_FINAL_HITMARK),
                ]
            if origins.get("duration_frames") == "builtin":
                timing.duration_frames = float(windup + spin + trans + CHARGE_FINAL_DURATION)
            for t, val in CHARGE_FINAL_TRANSITIONS.items():
                if origins.get(f"transition_frames.{t}") == "builtin":
                    if val == 0 or t == "charged":
                        timing.transition_frames[t] = float(windup + spin)
                    else:
                        timing.transition_frames[t] = float(windup + spin + trans + val)

    def sample_cast(ctx, execution):
        if execution.actor != ctx.owner:
            return
        key = getattr(execution.action, "key", "")
        if key.startswith("normal_attack_"):
            runtime["last_normal"] = int(key[-1])
            runtime["ca_spin_end"] = -1
        elif key == "charged_attack":
            final, _ = parse_charged_params(getattr(execution.action, "params", {}) or {})
            if final:
                runtime["ca_spin_end"] = -1
            else:
                # 在 spin hitmark 到 finalStart 之间连续接 charged_attack 视为继续旋转。
                prev = ctx.world.last_action_category if hasattr(ctx.world, "last_action_category") else None
                # 根据实际调度出的第一段命中帧推算 finalStart = hit_frames[0] + 13
                hit_frames = execution.timing.hit_frames
                if hit_frames:
                    runtime["ca_spin_end"] = execution.start + int(hit_frames[0]) + CHARGE_FINAL_DELAY
        else:
            runtime["ca_spin_end"] = -1

        if key == "burst":
            parse_burst_extend(getattr(execution.action, "params", {}) or {})

    def roll_hit(ctx, execution, skill, hit_context):
        """护心铠期间普攻/重击命中时按战斗 RNG 决定是否触发全队治疗。"""
        state = ctx.state
        source = getattr(skill, "source", None)
        if (
            state is None
            or not state.shield_active
            or source is None
            or source.character_id != ctx.owner
            or skill.damage_type not in ("normal", "charged")
        ):
            return
        prob = heal_probability(ctx.member, state)
        triggered = True if prob >= 1.0 else (ctx.random() < prob)
        hit_context.character_inputs[ctx.owner] = NoelleHitInputs(heal_triggered=triggered)

    def resolved(ctx, execution, skill):
        """突破四：诺艾尔普攻或重击命中每累计 4 次，减少护心铠 1 秒冷却（0.1 秒限频）。"""
        state = ctx.state
        source = getattr(skill, "source", None)
        if (
            state is None
            or ctx.member.character.ascension < 4
            or source is None
            or source.character_id != ctx.owner
            or skill.damage_type not in ("normal", "charged")
        ):
            return
        if not ctx.ready("noelle.a4_icd"):
            return
        ctx.gate("noelle.a4_icd", A4_ICD_FRAMES, inclusive=False)
        if state.a4_hits + 1 >= A4_HIT_COUNT:
            state.a4_hits = 0
            if ctx.on_cooldown("skill"):
                ctx.reduce_cooldown("skill", A4_CD_REDUCTION_FRAMES)
                record_rule("a4", True, "突破四累计 4 次命中，减少护心铠 1 秒冷却")
            else:
                record_rule("a4", True, "突破四累计 4 次命中（护心铠未在冷却中）")
        else:
            state.a4_hits += 1

    def followup_delay(ctx, followup, index):
        source = getattr(followup.skill, "source", None)
        if getattr(source, "key", "") == "c4_shield_explode":
            return 0
        return None

    def expire_state(ctx, key, target):
        name = key.removeprefix("noelle.")
        if not key.startswith("noelle.") or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        roll_hit=roll_hit,
        resolved=resolved,
        followup_delay=followup_delay,
        expire_state=expire_state,
    )
