"""凝光的时间相关特例：
- 普攻三变体（left/right/twirl）互斥随机轮换，冲刺后必为 left；每发 2 枚宝石于出手帧锁面板、+travel 帧命中，仅赋予 1 枚星璇；
- 战技第 17 帧锁面板并产 3/4 颗岩微粒（6 秒冷却），展开 30 秒璇玑屏（支持 noscreen=1 第 1 帧碎裂）；
- 爆发第 0 帧锁面板发射 6 枚宝石；若场上有璇玑屏，摧毁屏风并以战技第 17 帧快照于第 154+travel 帧额外发射 6 枚宝石；
- 重击消耗全部星璇（0~7 枚），仍处于普攻或重击动画中时省去 15 帧前摇，主宝石 1U 附着、星璇 2U 附着；
- 突破四：场上存在璇玑屏时，任意角色冲刺获得 10 秒 12% 岩元素伤害加成；
- 二命：璇玑屏碎裂且战技在冷却中时重置战技冷却（6 秒内置冷却）；
- 六命：施放爆发时获得 7 枚星璇；退场清空全部星璇。
"""
import random

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import attack_speed_adjust
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .actions import cast_screen_gem
from .definition import (
    A4_NAME,
    ATTACK_OPTIONS,
    BURST_HITMARKS,
    BURST_PARAMS,
    BURST_SCREEN_EXTRA_DELAY,
    C2_CD_FRAMES,
    C2_NAME,
    CHARGE_C6_HITMARKS,
    CHARGE_DURATIONS,
    CHARGE_HITMARKS,
    CHARGE_JADE_HITMARKS,
    CHARGE_PARAMS,
    CHARGE_TRANSITIONS,
    CHARGE_WINDUP_SAVED,
    CHARACTER_ID,
    DEFAULT_BURST_TRAVEL,
    DEFAULT_CHARGE_TRAVEL,
    DEFAULT_NORMAL_TRAVEL,
    DEFINITION,
    MAX_STAR_JADES_C6,
    NORMAL_DURATIONS,
    NORMAL_GEMS,
    NORMAL_HITMARKS,
    NORMAL_PARAMS,
    NORMAL_TRANSITIONS,
    SCREEN_DURATION_FRAMES,
    SKILL_HITMARK,
    SKILL_PARAMS,
    SKILL_PARTICLE_FOUR_CHANCE,
    SKILL_PARTICLE_ICD_FRAMES,
)
from .mechanics import (
    a4_applied_effect,
    award_star_jade,
    parse_burst_params,
    parse_noscreen,
    parse_travel,
    record_rule,
)

ACTION_PARAMS = {
    "normal_attack_1": NORMAL_PARAMS,
    "charged_attack": CHARGE_PARAMS,
    "skill": SKILL_PARAMS,
    "burst": BURST_PARAMS,
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter() -> BattleAdapter:
    runtime = {
        "skill_snapshot": None,
        "skill_cast_frame": -9999,
        "last_c2_reset": -9999,
        "pending_attack": None,
        "variant_rng": random.Random(0),  # 开战 initialize 时按战斗种子重设
    }
    # 已赋予星璇的普攻施放：按 id 去重并持有对象本身，防止旧施放被回收后 id 被新施放复用而漏给星璇。
    awarded_normals: dict[int, object] = {}

    def initialize(ctx, supplied):
        # 普攻 / 重击变体用开战时从战斗随机源派生的独立序列：随种子变化（gcsim 每次迭代随机），
        # 但动作帧数不受暴击等其他抽样次数影响。
        runtime["variant_rng"] = random.Random(int(ctx.random() * 2**32))
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def in_state(ctx, previous, kinds) -> bool:
        """gcsim Player.CurrentState()：上一个前台动作是凝光的这些类别、且其动画（AnimationLength）尚未结束。
        切人会清空 previous；待机超过动画长度后回到 Idle。"""
        if previous not in kinds:
            return False
        fg = ctx.foreground
        return fg is not None and fg.actor == ctx.owner and ctx.frame <= fg.end

    def coordinated_variant(state):
        return state.prev_attack if state is not None else "left"

    def _destruct_screen(ctx) -> None:
        state = ctx.state
        if state is None or not state.screen_active:
            return
        state.screen_active = False
        ctx.version("ningguang.screen")
        ctx.remove_construct('screen')
        if _cons(ctx) >= 2 and ctx.frame - runtime["last_c2_reset"] >= C2_CD_FRAMES and ctx.on_cooldown("skill"):
            runtime["last_c2_reset"] = ctx.frame
            ctx.reset_cooldown("skill")
            record_rule("c2", True, f"{C2_NAME}：璇玑屏碎裂，重置战技冷却", frame=ctx.frame)

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        params = ctx.action_params

        if key == "normal_attack_1":
            travel = parse_travel(params, default=DEFAULT_NORMAL_TRAVEL)
            prev_atk = state.prev_attack if state is not None else "left"
            # gcsim 每次普攻都抽一次变体，冲刺动画中出手固定为左手。
            chosen = ATTACK_OPTIONS[prev_atk][runtime["variant_rng"].randrange(2)]
            if in_state(ctx, previous, ("dash",)):
                chosen = "left"
            runtime["pending_attack"] = chosen

            hitmark = NORMAL_HITMARKS[chosen]
            if origins.get("duration_frames") == "builtin":
                timing.duration_frames = float(NORMAL_DURATIONS[chosen])
            for trans, val in NORMAL_TRANSITIONS[chosen].items():
                if origins.get(f"transition_frames.{trans}") == "builtin":
                    timing.transition_frames[trans] = val
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [float(hitmark + travel)] * NORMAL_GEMS
                timing.snapshot_frame = float(hitmark)
            # 替换变体帧数后重新应用攻速缩放
            attack_speed_adjust(timing, origins, ctx.attack_speed())
            return

        if key == "charged_attack":
            travel = parse_travel(params, default=DEFAULT_CHARGE_TRAVEL)
            prev_atk = state.prev_attack if state is not None else "left"
            charge_type = ATTACK_OPTIONS[prev_atk][runtime["variant_rng"].randrange(2)]
            if in_state(ctx, previous, ("normal",)):
                charge_type = "right" if prev_atk == "right" else "left"
            windup = CHARGE_WINDUP_SAVED if in_state(ctx, previous, ("normal", "charged")) else 0

            if origins.get("duration_frames") == "builtin":
                timing.duration_frames = float(CHARGE_DURATIONS[charge_type] - windup)
            for trans, val in CHARGE_TRANSITIONS[charge_type].items():
                if origins.get(f"transition_frames.{trans}") == "builtin":
                    timing.transition_frames[trans] = val - windup

            jades = state.star_jades if state is not None else 0
            main_hitmark = CHARGE_HITMARKS[charge_type] - windup
            jade_table = CHARGE_C6_HITMARKS if jades == MAX_STAR_JADES_C6 else CHARGE_JADE_HITMARKS
            jade_hitmark = jade_table[charge_type] - windup

            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [float(main_hitmark + travel)] + [float(jade_hitmark + travel)] * jades
                timing.hit_snapshot_frames = {
                    0: float(main_hitmark),
                    **{i: float(jade_hitmark) for i in range(1, jades + 1)},
                }
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=1.0, icd_group="ningguang.charged", blunt=True),
                    **{
                        i: AttachmentConfig(aura_units=2.0, icd_group="ningguang.charged", blunt=True)
                        for i in range(1, jades + 1)
                    },
                }
            return

        if key == "skill":
            parse_noscreen(params)
            return

        if key == "burst":
            jade, _, travel = parse_burst_params(params)
            if origins.get("hit_frames") == "builtin":
                timing.hit_frames = [float(BURST_HITMARKS[i] + travel) for i in range(jade)]
                timing.snapshot_frame = 0.0
                timing.hit_applications = {
                    i: AttachmentConfig(aura_units=2.0, icd_group="ningguang.burst", blunt=True)
                    for i in range(jade)
                }
            return

        if key == "screen_gem":
            _, screen, travel = parse_burst_params(params)
            hit_frame = float(BURST_HITMARKS[-1] + BURST_SCREEN_EXTRA_DELAY + travel)
            timing.hit_frames = [hit_frame] * screen
            timing.snapshot_frame = None
            timing.hit_applications = {
                i: AttachmentConfig(aura_units=2.0, icd_group="ningguang.burst", blunt=True)
                for i in range(screen)
            }

    def prepare_inputs(ctx, execution):
        if execution.background:
            return
        if getattr(execution.action, "key", "") != "dash":
            return
        state = ctx.state
        if state is None or not state.screen_active:
            return
        if ctx.member.character.ascension < 4:
            return
        actor = execution.actor
        actor_index = ctx.world.active_index
        ctx.run_effects(ActionEffects(applied_effects=[a4_applied_effect(actor_index)]), A4_NAME)
        record_rule("a4", True, f"{A4_NAME}：穿过璇玑屏获得 12% 岩元素伤害加成", target_id=actor)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, "key", "")
        state = ctx.state
        params = getattr(execution.action, "params", None) or {}

        if key == "normal_attack_1":
            if state is not None and runtime["pending_attack"] is not None:
                state.prev_attack = runtime["pending_attack"]
                runtime["pending_attack"] = None
            return

        if key == "skill":
            if state is None:
                return
            if state.screen_active:
                _destruct_screen(ctx)
            state.screen_active = True
            runtime["skill_cast_frame"] = execution.start
            screen_ver = ctx.version("ningguang.screen")

            def expire_screen(ver=screen_ver):
                if ctx.current("ningguang.screen", ver) and state is not None:
                    state.screen_active = False

            ctx.schedule(execution.start + SCREEN_DURATION_FRAMES, expire_screen, priority=0)
            ctx.spawn_construct('screen', SCREEN_DURATION_FRAMES, lambda: _destruct_screen(ctx))

            def capture_screen_snap(ver=screen_ver):
                # 即使屏风在第 1 帧因 noscreen 被摧毁，战技伤害仍于第 17 帧锁面板
                snap = capture_stat_snapshot(ctx.world, ctx.index)
                runtime["skill_snapshot"] = snap
                ctx.log("stat_snapshot", action="jade_screen", buffs=[e.buff.name for e in snap.buffs])

            ctx.schedule(execution.start + SKILL_HITMARK, capture_screen_snap, priority=0)

            noscreen = parse_noscreen(params)
            if noscreen != 0:
                ctx.schedule(
                    execution.start + 1,
                    lambda ver=screen_ver: _destruct_screen(ctx) if ctx.current("ningguang.screen", ver) else None,
                    priority=0,
                )
            return

        if key == "burst":
            if state is None or not state.screen_active:
                return
            _, screen, travel = parse_burst_params(params)
            _destruct_screen(ctx)
            if screen > 0:
                snap = runtime["skill_snapshot"]
                if snap is None or ctx.frame < runtime["skill_cast_frame"] + SKILL_HITMARK:
                    snap = capture_stat_snapshot(ctx.world, ctx.index)
                burst_level = DEFINITION.action_level(ctx.world, "combat3")
                ctx.schedule(
                    execution.start,
                    lambda s=snap, lv=burst_level, sc=screen, tr=travel: ctx.start_action(
                        cast_screen_gem(screen=sc, travel=tr, level=lv, level_mode="final"),
                        snapshot=s,
                    ),
                    priority=1,
                )
                record_rule("starshatter", True, f"天权崩玉：消耗璇玑屏发射 {screen} 枚额外宝石", travel=travel)

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.star_jades > 0:
            ctx.state.star_jades = 0

    def resolved(ctx, execution, skill_obj):
        source = getattr(skill_obj, "source", None)
        if source is None or source.character_id != CHARACTER_ID:
            return
        if source.key == "normal_attack":
            if awarded_normals.get(id(execution)) is not execution:
                awarded_normals[id(execution)] = execution
                award_star_jade(ctx.state, on_field=(ctx.active_id == ctx.owner))
            return
        if source.key == "skill":
            if not ctx.ready("ningguang.particle_icd"):
                return
            ctx.gate("ningguang.particle_icd", SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
            count = 4 if ctx.random() < SKILL_PARTICLE_FOUR_CHANCE else 3
            ctx.particles(count, "geo")

    return BattleAdapter(
        normal_count=1,
        action_params=ACTION_PARAMS,
        coordinated_variant=coordinated_variant,
        initialize=initialize,
        adjust_timing=adjust_timing,
        prepare_inputs=prepare_inputs,
        sample_cast=sample_cast,
        before_switch=before_switch,
        resolved=resolved,
    )
