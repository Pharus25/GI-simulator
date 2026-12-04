"""魈的时间相关特例：多充能战技与一命、非爆发产球、突破四第 15 帧叠层与 7 秒到期、
爆发 957 帧与退场解除、突破一每 180 帧递进、每秒生命流失（第 117～897 帧共 14 次）、
爆发期间跳跃帧与重击共用普攻附着冷却、下落碰撞参数、六命充能恢复与无冷却窗口。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.xianyun.models import adeptal_airborne
from .definition import (
    A1_INTERVAL_FRAMES,
    A1_MAX_STACKS,
    A1_NAME,
    A1_STEP_BONUS,
    A4_DELAY_FRAMES,
    A4_DURATION_FRAMES,
    BURST_DRAIN_FIRST_FRAME,
    BURST_DRAIN_INTERVAL_FRAMES,
    BURST_DRAIN_TICKS,
    BURST_DURATION_FRAMES,
    BURST_JUMP_DURATION,
    BURST_JUMP_TRANSITIONS,
    BURST_NAME,
    C1_SKILL_CHARGES,
    C6_DURATION_FRAMES,
    PLUNGE_COLLISION_FRAME,
    XIANYUN_COLLISION_FRAMES,
    XIANYUN_PLUNGE_TIMINGS,
    PLUNGE_PARAMS,
    SKILL_CHARGES,
    SKILL_COOLDOWN_FRAMES,
    SKILL_PARTICLES,
)
from .mechanics import (
    EXPIRY_KEYS,
    ID,
    apply_burst_drain,
    expire_in_place,
    gain_a4_stack,
    plunge_collision_enabled,
    record_rule,
)

ACTION_PARAMS = {'low_plunge': PLUNGE_PARAMS, 'high_plunge': PLUNGE_PARAMS}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def battle_adapter() -> BattleAdapter:
    skill_particles_eligible = False

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def charges(ctx, key: str) -> int:
        if key == 'skill':
            return C1_SKILL_CHARGES if _cons(ctx) >= 1 else SKILL_CHARGES
        return 1

    def adjust_timing(ctx, key, previous, timing, origins):
        state = ctx.state
        burst_active = state is not None and state.burst_active
        if key == 'jump' and burst_active:
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(BURST_JUMP_DURATION)
            for target, frames in BURST_JUMP_TRANSITIONS.items():
                if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                    timing.transition_frames[target] = frames
        elif key in ('low_plunge', 'high_plunge'):
            collision_frame = PLUNGE_COLLISION_FRAME
            if adeptal_airborne(ctx.world):
                # 闲云仙力助推期间改用 gcsim 的 XY / XYX 下落帧（跳跃本身由闲云的 adjust_party_timing 处理）。
                duration, transitions, hit = XIANYUN_PLUNGE_TIMINGS[key, burst_active]
                collision_frame = XIANYUN_COLLISION_FRAMES[burst_active]
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = float(duration)
                for target in set(timing.transition_frames) | set(transitions):
                    if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
                        if target in transitions:
                            timing.transition_frames[target] = float(transitions[target])
                        else:
                            timing.transition_frames.pop(target, None)
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(hit)]
            if plunge_collision_enabled(ctx.action_params) and origins.get('hit_frames') == 'builtin':
                plunge_hit = timing.hit_frames[-1]
                timing.hit_frames = [float(collision_frame), plunge_hit]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0, icd_frames=0),
                    1: AttachmentConfig(aura_units=1, icd_frames=0, blunt=True),
                }
        elif key == 'charged_attack' and burst_active:
            if origins.get('icd_group') in (None, 'builtin'):
                timing.icd_group = 'xiao.normal'
        elif key == 'skill' and state is not None and state.c6_active:
            if origins.get('cooldown_frames') == 'builtin':
                timing.cooldown_frames = 0.0

    def sample_cast(ctx, execution):
        nonlocal skill_particles_eligible
        key = _action_key(execution)
        if key == 'skill':
            state = ctx.state
            skill_particles_eligible = state is None or not state.burst_active
            if ctx.member.character.ascension >= 4:
                def apply_a4():
                    if ctx.state is None:
                        return
                    gain_a4_stack(ctx.state)
                    a4_version = ctx.version('a4')

                    def expire_a4():
                        if not ctx.current('a4', a4_version):
                            return
                        expire_in_place(ctx.world, 'a4')
                        ctx.log('state_expire', key='xiao.a4', target_id=None)

                    ctx.schedule(ctx.frame + A4_DURATION_FRAMES, expire_a4, priority=0)

                ctx.schedule(execution.start + A4_DELAY_FRAMES, apply_a4)

    def state_event(ctx, event):
        if event.source_id != ID:
            return False
        if event.key == 'xiao.burst' and event.operation == 'refresh':
            start = ctx.frame
            version = ctx.version('burst')
            if ctx.member.character.ascension >= 1:
                for step in range(1, A1_MAX_STACKS):
                    target_stacks = step + 1

                    def step_a1(stacks=target_stacks):
                        if not ctx.current('burst', version) or ctx.state is None or not ctx.state.burst_active:
                            return
                        ctx.state.a1_stacks = stacks
                        record_rule('a1', True, f'{A1_NAME}：伤害加成递增', stacks=stacks, bonus=stacks * A1_STEP_BONUS)

                    ctx.schedule(start + step * A1_INTERVAL_FRAMES, step_a1, priority=0)

            for tick_index in range(BURST_DRAIN_TICKS):
                def drain_tick():
                    if not ctx.current('burst', version) or ctx.state is None or not ctx.state.burst_active:
                        return
                    effects = ActionEffects()
                    events = apply_burst_drain(ctx.world, effects)
                    for health_event in events:
                        ctx.log('health', **health_event.model_dump(exclude={'source_id'}))
                    if effects.state_events or effects.energy_events or effects.applied_effects:
                        ctx.run_effects(effects, BURST_NAME)

                ctx.schedule(start + BURST_DRAIN_FIRST_FRAME + tick_index * BURST_DRAIN_INTERVAL_FRAMES, drain_tick)

            def expire_burst():
                if not ctx.current('burst', version):
                    return
                expire_in_place(ctx.world, 'burst')
                ctx.log('state_expire', key='xiao.burst', target_id=None)

            ctx.schedule(start + BURST_DURATION_FRAMES, expire_burst, priority=0)
            return True

        if event.key == 'xiao.c6' and event.operation == 'refresh':
            ctx.reduce_cooldown('skill', SKILL_COOLDOWN_FRAMES)
            c6_version = ctx.version('c6')

            def expire_c6():
                if not ctx.current('c6', c6_version):
                    return
                expire_in_place(ctx.world, 'c6')
                ctx.log('state_expire', key='xiao.c6', target_id=None)

            ctx.schedule(ctx.frame + C6_DURATION_FRAMES, expire_c6, priority=0)
            return True

        return False

    def resolved(ctx, execution, skill):
        nonlocal skill_particles_eligible
        source = skill.source
        if source is None or source.character_id != ctx.owner or source.key != 'skill':
            return
        if skill_particles_eligible:
            skill_particles_eligible = False
            ctx.particles(SKILL_PARTICLES, 'anemo')

    def before_switch(ctx):
        if ctx.state is not None and ctx.state.burst_active and ctx.active_id == ctx.owner:
            expire_in_place(ctx.world, 'burst')
            ctx.version('burst')
            ctx.invalidate_state('xiao.burst')
            ctx.log('state_expire', key='xiao.burst', target_id=None, reason='switch')

    def expire_state(ctx, key, target):
        name = key.removeprefix('xiao.')
        if not key.startswith('xiao.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=6,
        action_params=ACTION_PARAMS,
        initialize=initialize,
        charges=charges,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        state_event=state_event,
        resolved=resolved,
        before_switch=before_switch,
        expire_state=expire_state,
    )
