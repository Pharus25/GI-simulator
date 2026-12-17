"""卡维的时间相关特例：
- 战技第 35 帧命中（2 个草微粒），命中后 3 帧令草原核迸发，1 命第 33 帧起受治疗加成；
- 爆发第 36 帧命中并令草原核迸发，同帧开启繁绘隅穹（12 秒，退场解除），2 命攻速；
- 突破四叠层、6 命天园之光、突破一治疗的限频。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from .actions import cast_light
from .definition import (
    A1_GATE_FRAMES, A1_NAME, A4_GATE_FRAMES, BURST_HITMARK, C1_NAME, C1_START_FRAME, C2_ATTACK_SPEED, C6_GATE_FRAMES,
    C6_LIGHT_DELAY, C6_NAME, CHARACTER_ID, DEFINITION, PARTICLE_GATE_FRAMES, SKILL_HITMARK, SKILL_PARTICLES,
    SKILL_RUPTURE_DELAY,
)
from .mechanics import (
    a1_healing, add_mastery_stack, c1_effect, cons_of, expire_in_place, own_basic_attack, record_rule, state_of,
)


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied):
        state_of(ctx.world).battle_managed = True

    def rupture(ctx, reason):
        count = ctx.rupture_dendro_cores()
        if count:
            record_rule("rupture", True, f"{reason}：草原核立即迸发", count=count)

    def open_dome(ctx, level):
        rupture(ctx, "繁绘隅穹")
        state = ctx.state
        state.burst_active, state.burst_level, state.mastery_stacks = True, level, 0
        version = ctx.version("burst")
        # gcsim 的状态在到期那一帧仍然有效。
        end = ctx.frame + round(DEFINITION.named_parameter("burst_duration", level) * 60) + 1
        ctx.schedule(end, lambda: expire_in_place(ctx.world) if ctx.current("burst", version) else None, priority=0)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, "key", "")
        hit = execution.timing.hit_frames[0] if execution.timing.hit_frames else None
        if key == "skill":
            ctx.schedule(execution.start + (SKILL_HITMARK if hit is None else hit) + SKILL_RUPTURE_DELAY,
                         lambda: rupture(ctx, "画则巧施"))
            if cons_of(ctx.member) >= 1:
                ctx.schedule(execution.start + C1_START_FRAME, lambda: ctx.run_effects(
                    ActionEffects(applied_effects=[c1_effect(ctx.index)]), C1_NAME))
        elif key == "burst":
            level = DEFINITION.action_level(ctx.world, "combat3")
            ctx.schedule(execution.start + (BURST_HITMARK if hit is None else hit), lambda: open_dome(ctx, level))

    def resolved(ctx, execution, skill):
        if skill.source is not None and skill.source.key == "skill_scan" and ctx.ready("particles"):
            ctx.gate("particles", PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(SKILL_PARTICLES, "dendro")
        if not ctx.state.burst_active or not own_basic_attack(skill):
            return
        if ctx.ready("a4") and add_mastery_stack(ctx.world):
            ctx.gate("a4", A4_GATE_FRAMES, inclusive=True)
        if cons_of(ctx.member) >= 6 and ctx.ready("c6"):
            ctx.gate("c6", C6_GATE_FRAMES, inclusive=True)
            record_rule("c6", True, f"{C6_NAME}：释放天园之光")
            ctx.schedule(ctx.frame, lambda: ctx.start_action(cast_light()))
            ctx.schedule(ctx.frame + C6_LIGHT_DELAY, lambda: rupture(ctx, "天园之光"))

    def state_event(ctx, event):
        """突破一：每 0.5 秒至多治疗一次。"""
        if event.source_id != CHARACTER_ID or event.key != "kaveh.a1":
            return False
        if ctx.ready("a1"):
            ctx.gate("a1", A1_GATE_FRAMES, inclusive=True)
            record_rule("a1", True, f"{A1_NAME}：草原核伤害命中卡维，恢复生命值")
            ctx.run_effects(ActionEffects(healings=[a1_healing()]), A1_NAME)
        return True

    def party_switch(ctx, previous, current):
        if previous == CHARACTER_ID:
            ctx.version("burst")
            expire_in_place(ctx.world)

    def attack_speed(ctx):
        return C2_ATTACK_SPEED if cons_of(ctx.member) >= 2 and ctx.state.burst_active else 0

    def expire_state(ctx, key, target):
        return key == "kaveh.burst" and expire_in_place(ctx.world)

    return BattleAdapter(
        normal_count=4, talent_categories={"light": "burst"}, initialize=initialize, sample_cast=sample_cast,
        resolved=resolved, state_event=state_event, party_switch=party_switch, attack_speed=attack_speed,
        expire_state=expire_state,
    )
