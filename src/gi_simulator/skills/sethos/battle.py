"""赛索斯的时间相关特例：
- 普攻、瞄准射击的飞行时间；突破一按施放时能量缩短蓄力，出手帧消耗能量；
- 箭矢出手帧采样寂想瞑影、热砂炫影；
- 爆发、突破四、二命、六命的计时，退场解除寂想瞑影。
"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from .definition import (
    A1_NAME, A1_SECONDS_PER_ENERGY, AIMED_KEYS, AIM_START_FRAME, CHARACTER_ID, DEFAULT_TRAVEL, PARTICLE_GATE_FRAMES,
    SKILL_PARTICLES, TRAVEL_PARAMS,
)
from .mechanics import EXPIRY_KEYS, consume_energy, counted_energy, expire_in_place, state_of
from .models import SethosHitInputs

NORMALS = frozenset(("normal_attack_1", "normal_attack_2", "normal_attack_3"))
ACTION_PARAMS = {key: TRAVEL_PARAMS for key in NORMALS | AIMED_KEYS}


def battle_adapter() -> BattleAdapter:
    # {id(execution): (execution, {段索引: SethosHitInputs})}：各段箭矢出手帧采样的状态。
    releases = {}

    def initialize(ctx, supplied):
        state_of(ctx.world).battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        if key not in ACTION_PARAMS:
            return
        travel = ctx.action_params.get("travel", DEFAULT_TRAVEL)
        if travel < 0:
            raise ValueError(f"sethos: travel must be non-negative, got {travel}")
        if travel != DEFAULT_TRAVEL and origins.get("hit_frames") == "builtin":
            timing.hit_frames = [frame + travel - DEFAULT_TRAVEL for frame in timing.hit_frames]
        if key not in AIMED_KEYS or timing.snapshot_frame is None or origins.get("hit_frames") != "builtin":
            return
        # 突破一：按施放时的能量缩短蓄力（取整与上限同 gcsim）。
        skip = min(int(A1_SECONDS_PER_ENERGY * counted_energy(ctx.world) * 60), timing.snapshot_frame - AIM_START_FRAME)
        if skip > 0:
            timing.duration_frames -= skip
            timing.transition_frames = {k: v - skip for k, v in timing.transition_frames.items()}
            timing.snapshot_frame -= skip
            timing.hit_frames = [frame - skip for frame in timing.hit_frames]

    def sample_cast(ctx, execution):
        key, timing = getattr(execution.action, "key", ""), execution.timing
        if key not in ACTION_PARAMS:
            return
        sampled = {}
        releases[id(execution)] = execution, sampled
        energy = counted_energy(ctx.world)
        for index, hit in enumerate(timing.hit_frames):
            frame = timing.hit_snapshot_frames.get(index, timing.snapshot_frame)
            frame = execution.start + (hit if frame is None else min(frame, hit))
            # 先于同帧的锁面板入队：贯影箭消耗能量获得的二命层数计入自身。
            ctx.schedule(frame, lambda index=index: release(ctx, key, index, sampled, energy))

    def release(ctx, key, index, sampled, energy):
        state = ctx.state
        sampled[index] = SethosHitInputs(dusk_bolt=state.burst_active, hot_sand=state.hot_sand, counted_energy=energy)
        if key == "charged_attack":
            consume(ctx, key, energy)
        elif key == "charged_attack_1":  # gcsim 在锁面板之后才消耗，二命层数不计入自身
            ctx.schedule(ctx.frame, lambda: consume(ctx, key, energy), priority=2)

    def consume(ctx, key, energy):
        effects = ActionEffects()
        consume_energy(ctx.world, effects, key, energy)
        if effects.energy_events:
            ctx.run_effects(effects, A1_NAME)

    def prepare_hit(ctx, execution, context):
        entry = releases.get(id(execution))
        if execution.actor != CHARACTER_ID or entry is None or entry[0] is not execution:
            return
        index = len(execution.effects.damages) - execution.remaining
        if index in entry[1]:
            context.character_inputs[CHARACTER_ID] = entry[1][index]
        if execution.remaining == 1:
            del releases[id(execution)]

    def resolved(ctx, execution, skill):
        if skill.source is not None and skill.source.key == "skill_hit" and ctx.ready("particles"):
            ctx.gate("particles", PARTICLE_GATE_FRAMES, inclusive=True)
            ctx.particles(SKILL_PARTICLES, "electro")

    def state_event(ctx, event):
        key = event.key.removeprefix("sethos.")
        if event.source_id != CHARACTER_ID or key not in EXPIRY_KEYS:
            return False
        version = ctx.version(key)
        # gcsim 的状态在到期那一帧仍然有效；重新获得热砂炫影是排队任务，恰好在第 15 秒执行。
        end = ctx.frame + round(event.duration * 60) + (0 if key == "a4_ready" else 1)
        ctx.schedule(end, lambda: expire_in_place(ctx.world, key) if ctx.current(key, version) else None, priority=0)
        return True

    def party_switch(ctx, previous, current):
        if previous == CHARACTER_ID:
            ctx.version("burst")
            expire_in_place(ctx.world, "burst")

    return BattleAdapter(
        normal_count=3, action_params=ACTION_PARAMS,
        talent_categories={"aimed_shot": "normal", "charged_attack_1": "normal"}, initialize=initialize,
        adjust_timing=adjust_timing, sample_cast=sample_cast, prepare_hit=prepare_hit, resolved=resolved,
        state_event=state_event, party_switch=party_switch,
    )
