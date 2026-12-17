"""重云的时间相关特例：
- 灵刃·重华叠霜第 36 帧展开 10 秒领域（至第 636 帧），第 36 帧起每 60 帧（共 11 次）与切人时为当前场上角色刷新领域增益（持续时间为附魔持续时间 2.0~3.0 秒）；
- 战技初始伤害与突破四追冰剑诀均在第 0 帧锁定面板；领域自然消失于第 655 帧落地追冰剑诀，重放战技替换旧领域时于第 81 帧以旧快照落地；
- 战技命中产 4 颗冰微粒（0.2 秒内置冷却）；
- 突破一领域内近战角色常驻 +8% 普攻攻速；
- 二命领域内（不限武器类型）施放战技与爆发冷却减少 15%；
- 一命第四段普攻在第 53 / 58 / 63 帧释放 3 道冰之刃（实时面板，不受取消影响）；
- 四命前台命中受冰影响敌人 2 秒内置冷却门控；
- 六命爆发追加第 4 柄灵刃（第 77 帧）。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.data.upstream import read_character_weapon_type
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.constellations import constellation_level
from .actions import cast_a4_blade
from .definition import (
    A1_ATTACK_SPEED,
    A4_EXPIRY_DELAY_FRAMES,
    A4_NAME,
    A4_REPLACE_DELAY_FRAMES,
    BURST_BLADES,
    BURST_HITMARK_C6,
    C1_BLADE_INTERVAL_FRAMES,
    C1_FIRST_HITMARK,
    C2_COOLDOWN_REDUCTION,
    C4_ICD_FRAMES,
    CHARACTER_ID,
    DEFINITION,
    FIELD_DURATION_FRAMES,
    FIELD_TICK_INTERVAL_FRAMES,
    MELEE_WEAPONS,
    SKILL_HITMARK,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_PARTICLES,
)
from .mechanics import EXPIRY_KEYS, expire_in_place, record_rule
from .models import ChongyunHitInputs


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def battle_adapter() -> BattleAdapter:
    field_state = {"until": -1, "snap": None, "level": 10, "infuse_frames": 120}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def refresh_infuse(ctx, member_id: int, frames: int):
        state = ctx.state
        if state is None:
            return
        if member_id not in state.infused_members:
            state.infused_members.append(member_id)
        key = f"chongyun.infuse.{member_id}"
        version = ctx.version(key)

        def clear_member():
            if not ctx.current(key, version):
                return
            if state is not None and member_id in state.infused_members:
                state.infused_members.remove(member_id)

        # gcsim Expiry() > *c.f：到期当帧即失效，priority=0 先于当帧动作和命中清除。
        ctx.schedule(ctx.frame + frames, clear_member, priority=0)

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == "burst" and _cons(ctx) >= 6 and len(timing.hit_frames) == BURST_BLADES:
            timing.hit_frames = [*timing.hit_frames, float(BURST_HITMARK_C6)]

    def sample_cast(ctx, execution):
        if getattr(execution.action, "key", "") != "skill":
            return
        cast_frame = execution.start
        state = ctx.state
        ascension = ctx.member.character.ascension

        old_active = field_state["until"] > cast_frame
        old_snap = field_state["snap"]
        old_level = field_state["level"]

        field_ver = ctx.version("chongyun.field")

        if old_active and ascension >= 4 and old_snap is not None:
            ctx.schedule(
                cast_frame + A4_REPLACE_DELAY_FRAMES,
                lambda s=old_snap, lv=old_level, v=field_ver: (
                    ctx.start_action(cast_a4_blade(level=lv, level_mode="final"), snapshot=s)
                    if ctx.current("chongyun.field", v)
                    else None
                ),
            )
            record_rule("a4", True, f"{A4_NAME}：旧领域被替换，预约追冰剑诀", level=old_level)

        new_snap = capture_stat_snapshot(ctx.world, ctx.index)
        ctx.log("stat_snapshot", action="a4_blade", buffs=[entry.buff.name for entry in new_snap.buffs])

        skill_level = DEFINITION.action_level(ctx.world, "combat2")
        infuse_frames = round(DEFINITION.named_parameter("infusion_duration", skill_level) * 60.0)
        start_frame = cast_frame + SKILL_HITMARK
        end_frame = start_frame + FIELD_DURATION_FRAMES

        field_state["snap"] = new_snap
        field_state["level"] = skill_level
        field_state["infuse_frames"] = infuse_frames
        field_state["until"] = end_frame

        def open_field():
            if not ctx.current("chongyun.field", field_ver) or state is None:
                return
            state.field_active = True
            state.field_level = skill_level

        ctx.schedule(start_frame, open_field, priority=0)

        for offset in range(0, FIELD_DURATION_FRAMES + 1, FIELD_TICK_INTERVAL_FRAMES):
            ctx.schedule(
                start_frame + offset,
                lambda v=field_ver, f=infuse_frames: (
                    refresh_infuse(ctx, ctx.active_id, f) if ctx.current("chongyun.field", v) else None
                ),
                priority=0,
            )

        def close_field():
            if not ctx.current("chongyun.field", field_ver) or state is None:
                return
            state.field_active = False

        ctx.schedule(end_frame, close_field, priority=2)

        if ascension >= 4:
            ctx.schedule(
                cast_frame + A4_EXPIRY_DELAY_FRAMES,
                lambda s=new_snap, lv=skill_level, v=field_ver: (
                    ctx.start_action(cast_a4_blade(level=lv, level_mode="final"), snapshot=s)
                    if ctx.current("chongyun.field", v)
                    else None
                ),
            )

    def party_switch(ctx, previous, current):
        state = ctx.state
        if state is not None and state.field_active and ctx.frame < field_state["until"]:
            refresh_infuse(ctx, current, field_state["infuse_frames"])

    def resolved(ctx, execution, skill):
        source = getattr(skill, "source", None)
        if source is None or source.character_id != CHARACTER_ID or source.key != "skill":
            return
        if not ctx.ready("chongyun.particle_icd"):
            return
        ctx.gate("chongyun.particle_icd", SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
        ctx.particles(SKILL_PARTICLES, "cryo")

    def prepare_hit(ctx, execution, context):
        if execution.actor == CHARACTER_ID and _cons(ctx) >= 4:
            context.character_inputs[CHARACTER_ID] = ChongyunHitInputs(c4_ready=ctx.ready("chongyun.c4_icd"))

    def state_event(ctx, event):
        if event.key == "chongyun.c4_icd":
            ctx.gate("chongyun.c4_icd", C4_ICD_FRAMES, inclusive=True)
            return True
        return False

    def expire_state(ctx, key, target):
        name = key.removeprefix("chongyun.")
        if not key.startswith("chongyun.") or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    def followup_delay(ctx, followup, ordinal):
        source = getattr(followup.skill, "source", None)
        if getattr(source, "key", "") == "c1_blade":
            return C1_FIRST_HITMARK + ordinal * C1_BLADE_INTERVAL_FRAMES
        return None

    def party_attack_speed(ctx, actor):
        state = ctx.state
        if state is None or ctx.member.character.ascension < 1 or actor not in state.infused_members:
            return 0.0
        member = next((m for m in ctx.world.party if m.character.id == actor), None)
        if member is None:
            return 0.0
        if read_character_weapon_type(member.character.id, name=member.character.name) in MELEE_WEAPONS:
            return A1_ATTACK_SPEED
        return 0.0

    def party_cooldown_reduction(ctx, actor, cooldown_key):
        state = ctx.state
        if (
            state is None
            or _cons(ctx) < 2
            or cooldown_key not in ("skill", "burst")
            or actor not in state.infused_members
        ):
            return 0.0
        return C2_COOLDOWN_REDUCTION

    return BattleAdapter(
        normal_count=4,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        party_switch=party_switch,
        resolved=resolved,
        prepare_hit=prepare_hit,
        state_event=state_event,
        expire_state=expire_state,
        followup_delay=followup_delay,
        party_attack_speed=party_attack_speed,
        party_cooldown_reduction=party_cooldown_reduction,
    )
