"""坎蒂丝的时间相关特例：
- 点按 / 长按战技第 16 / 91 帧命中（突破一受击提前 55 帧），命中产 2 / 3 个水微粒；长按冷却从第 89 帧起算，4 命缩短到点按的冷却；
- 爆发第 33 帧命中并开启赤冕祝祷（9 秒，1 命 12 秒）；
- 赤冕祝祷期间每 30 帧与角色登场时给场上近战角色刷新 60 帧水元素附魔；角色登场后 1 帧触发水波冲击，每次爆发至多 3 次；
- 6 命：其他场上角色的普攻造成元素伤害后 1 帧触发衍潮冲击，2.3 秒限频。
"""
from enka.enums.gi import Element

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.member_stats import resolve_member_stats
from .actions import cast_overflow, cast_wave
from .definition import (
    BURST_HITMARK, C4_NAME, C6_GATE_FRAMES, C6_NAME, CHARACTER_ID, DEFINITION, INFUSION_DURATION_FRAMES,
    INFUSION_INTERVAL_FRAMES, PARTICLE_GATE_FRAMES, PERFECT_WINDUP_FRAMES, SKILL_HOLD_COOLDOWN_START,
    SKILL_HOLD_PARTICLES, SKILL_TAP_PARTICLES,
)
from .mechanics import cons_of, crown_duration, expire_in_place, perfect_hold, record_rule, state_of
from .models import CandaceInputs

CAST_HP = "candace.cast_hp"
CAST_HP_KEYS = frozenset(("skill", "skill_hold", "burst", "wave", "overflow"))
TALENT_CATEGORIES = {"wave": "burst", "overflow": "burst"}
ACTION_PARAMS = {"skill_hold": frozenset(("perfect",))}


def adjust_timing(ctx, key, previous, timing, origins):
    if key != "skill_hold":
        return
    if perfect_hold(ctx.action_params):
        timing.duration_frames -= PERFECT_WINDUP_FRAMES
        timing.transition_frames = {k: v - PERFECT_WINDUP_FRAMES for k, v in timing.transition_frames.items()}
        if origins.get("hit_frames") == "builtin":
            timing.hit_frames = [frame - PERFECT_WINDUP_FRAMES for frame in timing.hit_frames]
        if origins.get("cooldown_start_frame") == "builtin":
            # gcsim 的 perfect 仍从第 89 帧起算冷却；按「立即完成蓄力」随动画一起提前。
            timing.cooldown_start_frame = float(SKILL_HOLD_COOLDOWN_START - PERFECT_WINDUP_FRAMES)
    if cons_of(ctx.member) >= 4 and origins.get("cooldown_frames") == "builtin":
        timing.cooldown_frames = DEFINITION.named_parameter("skill_tap_cooldown", 1) * 60
        record_rule("c4", True, f"{C4_NAME}：长按冷却缩短至与点按相同")


def battle_adapter() -> BattleAdapter:
    waves = {"left": 0}
    crown = {"until": -1}

    def initialize(ctx, supplied):
        state_of(ctx.world).battle_managed = True

    def crown_exists(ctx) -> bool:
        """gcsim 的状态在到期那一帧仍然有效。"""
        return ctx.frame <= crown["until"]

    def infuse(ctx, member_id):
        """gcsim burstInfuseFn：该角色在场且祝祷存在时附魔 60 帧，30 帧后再判断；退场或祝祷结束即停。"""
        if ctx.active_id != member_id or not crown_exists(ctx):
            return
        state = ctx.state
        if member_id not in state.infused_members:
            state.infused_members.append(member_id)
        expiry = ctx.version(f"infusion.{member_id}")

        def clear():
            if ctx.current(f"infusion.{member_id}", expiry) and member_id in state.infused_members:
                state.infused_members.remove(member_id)

        # gcsim 附魔在到期当帧失效（Expiry > f），先于当帧命中清除。
        ctx.schedule(ctx.frame + INFUSION_DURATION_FRAMES, clear, priority=0)
        source = ctx.version(f"tick.{member_id}")
        ctx.schedule(ctx.frame + INFUSION_INTERVAL_FRAMES,
                     lambda: infuse(ctx, member_id) if ctx.current(f"tick.{member_id}", source) else None)

    def open_crown(ctx, version, level):
        if not ctx.current("burst", version):
            return
        duration = round(crown_duration(level, cons_of(ctx.member)) * 60)
        state = ctx.state
        state.crown_active, state.crown_level = True, level
        crown["until"] = ctx.frame + duration
        record_rule("crown_infusion", True, "赤冕祝祷开始", duration_frames=duration)

        def close():
            if ctx.current("burst", version) and ctx.frame > crown["until"]:
                state.crown_active = False

        ctx.schedule(crown["until"] + 1, close, priority=0)
        infuse(ctx, CHARACTER_ID)

    def prepare_inputs(ctx, execution):
        own = execution.actor == ctx.owner
        if own and execution.start == ctx.frame and getattr(execution.action, "key", "") in CAST_HP_KEYS \
                and CAST_HP not in execution.cursors:
            # 排在动作起点的施放触发之后同帧读取（gcsim 先发施放事件再计算固定伤害）。
            def capture():
                execution.cursors[CAST_HP] = resolve_member_stats(ctx.world, ctx.index)["hp"]
            ctx.schedule(ctx.frame, capture)
        ctx.world.character_inputs[ctx.owner] = CandaceInputs(cast_hp=execution.cursors.get(CAST_HP) if own else None)

    def sample_cast(ctx, execution):
        if getattr(execution.action, "key", "") != "burst":
            return
        waves["left"] = int(DEFINITION.named_parameter("wave_count", 1))
        level = DEFINITION.action_level(ctx.world, "combat3")
        version = ctx.version("burst")
        hit_frame = execution.timing.hit_frames[0] if execution.timing.hit_frames else BURST_HITMARK
        ctx.schedule(execution.start + hit_frame, lambda: open_crown(ctx, version, level))

    def party_switch(ctx, previous, current):
        if not crown_exists(ctx):
            return
        infuse(ctx, current)
        if waves["left"] <= 0:
            return
        waves["left"] -= 1
        ctx.schedule(ctx.frame, lambda: ctx.start_action(cast_wave(level=ctx.state.crown_level, level_mode="final")))
        record_rule("wave", True, "角色登场，触发水波冲击", remaining=waves["left"])

    def resolved(ctx, execution, skill):
        key = skill.source.key if skill.source else ""
        if key in ("skill_tap", "skill_charged") and ctx.ready("particles"):
            ctx.gate("particles", PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(SKILL_TAP_PARTICLES if key == "skill_tap" else SKILL_HOLD_PARTICLES, "hydro")

    def observe_hit(ctx, execution, skill):
        if (cons_of(ctx.member) < 6 or not crown_exists(ctx) or skill.damage_type != "normal"
                or skill.element == Element.NONE or execution.actor == CHARACTER_ID or execution.actor != ctx.active_id
                or not ctx.ready("c6")):
            return
        ctx.gate("c6", C6_GATE_FRAMES, inclusive=True)
        ctx.schedule(ctx.frame, lambda: ctx.start_action(cast_overflow()))
        record_rule("c6", True, f"{C6_NAME}：普通攻击造成元素伤害，触发衍潮冲击", trigger=execution.actor)

    def expire_state(ctx, key, target):
        return key.startswith("candace.") and expire_in_place(ctx.world, key.removeprefix("candace."))

    return BattleAdapter(
        normal_count=4, talent_categories=TALENT_CATEGORIES, action_params=ACTION_PARAMS, initialize=initialize,
        adjust_timing=adjust_timing, prepare_inputs=prepare_inputs, sample_cast=sample_cast, party_switch=party_switch,
        resolved=resolved, observe_hit=observe_hit, expire_state=expire_state,
    )
