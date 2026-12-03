"""梦见月瑞希的时间相关特例：梦浮状态的动作限制与再次施放结束、持续攻击周期与飞行时间、战技产球间隔、
重击前摇、一命二十三夜待周期、点心生成时锁面板与拾取时机与退场结束梦浮。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (
    BURST_PARAMS,
    C1_DURATION,
    C1_FIRST_FRAME,
    C1_INTERVAL_FRAMES,
    CHARGED_WINDUP,
    CLOUD_TRAVEL,
    CLOUD_TRAVEL_MAX,
    DREAMDRIFTER_TERM,
    NORMAL_PARAMS,
    NORMAL_TRAVEL,
    PARTICLE_ICD_FRAMES,
    SKILL_PARAMS,
    SKILL_PARTICLES,
    SKIP_TICK_FRAMES,
    SNACK_EXPIRY_FRAME,
)
from .mechanics import EXPIRY_KEYS, ID, apply_c1_mark, end_dreamdrifter, expire_in_place, parse_frames

ACTION_PARAMS = {
    'normal_attack_1': NORMAL_PARAMS,
    'normal_attack_2': NORMAL_PARAMS,
    'normal_attack_3': NORMAL_PARAMS,
    'skill': SKILL_PARAMS,
    'burst': BURST_PARAMS,
}
TALENT_CATEGORIES = {'skill_cancel': 'skill', 'cloud': 'skill', 'snack': 'burst'}
# 再次施放元素战技（结束梦浮）不受战技冷却限制，也不进入冷却（gcsim ActionReady 直接放行）。
COOLDOWN_KEYS = {'skill_cancel': 'skill_cancel'}
# 梦浮期间 gcsim 只允许冲刺、行走、切人、元素爆发与再次施放元素战技。
DREAMDRIFTER_BLOCKED = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3', 'charged_attack',
                        'plunge_collision', 'low_plunge', 'high_plunge', 'jump')


def resolve_action(state, key: str) -> str:
    if key == 'skill' and state is not None and state.dreamdrifter_active:
        return 'skill_cancel'
    return key


def battle_adapter() -> BattleAdapter:
    # 每场战斗独立的闭合状态：最近一次战技的持续攻击飞行时间、首次发射推迟的跳数与剩余产球次数。
    cloud_travel = CLOUD_TRAVEL
    skip_ticks = 0
    particles_left = 0

    def stop_dreamdrifter(ctx, reason: str | None) -> None:
        """结束梦浮的计时、持续攻击与一命周期；``reason`` 为 None 时状态本身由动作效果（skill_cancel）结束。"""
        state = ctx.state
        if state is None or not state.dreamdrifter_active:
            return
        if reason is not None:
            end_dreamdrifter(state, reason)
        ctx.invalidate_state('yumemizukimizuki.dreamdrifter')
        ctx.cancel_period('yumemizukimizuki.cloud')
        ctx.version('c1')

    def schedule_c1(ctx, start: int) -> None:
        if constellation_level(ctx.member.character, ctx.member.constellation) < 1:
            return
        version = ctx.version('c1')

        def tick():
            state = ctx.state
            if not ctx.current('c1', version) or state is None or not state.dreamdrifter_active:
                return
            apply_c1_mark(ctx.world)
            ctx.state_event(StateEvent(source_id=ID, key='yumemizukimizuki.c1_mark', operation='refresh',
                                       duration=C1_DURATION))
            ctx.schedule(ctx.frame + C1_INTERVAL_FRAMES, tick)

        ctx.schedule(start + C1_FIRST_FRAME, tick)

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        state = ctx.state
        if key in DREAMDRIFTER_BLOCKED and state is not None and state.dreamdrifter_active:
            raise ValueError(f'yumemizukimizuki.{key}: not allowed during {DREAMDRIFTER_TERM}')
        params = ctx.action_params
        if key.startswith('normal_attack_') and 'travel' in params and origins.get('hit_frames') == 'builtin':
            travel = parse_frames(params, 'travel', NORMAL_TRAVEL)
            timing.hit_frames = [float(timing.snapshot_frame + travel)]
        elif key == 'charged_attack':
            # gcsim：上一动作的动画尚未结束（含结束当帧，gcsim 先执行动作再转为 Idle）时省去 14 帧前摇。
            foreground = ctx.foreground
            if foreground is not None and ctx.frame <= foreground.end:
                for field in ('duration_frames',):
                    if origins.get(field) == 'builtin':
                        setattr(timing, field, getattr(timing, field) - CHARGED_WINDUP)
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [f - CHARGED_WINDUP for f in timing.hit_frames]
                for transition, value in list(timing.transition_frames.items()):
                    if origins.get(f'transition_frames.{transition}') == 'builtin':
                        timing.transition_frames[transition] = value - CHARGED_WINDUP
        elif key == 'cloud' and origins.get('hit_frames') == 'builtin':
            timing.hit_frames = [float(cloud_travel)]
        elif key == 'snack' and state is not None and not state.snack_pickup and origins.get('hit_frames') == 'builtin':
            timing.hit_frames = [float(SNACK_EXPIRY_FRAME)]

    def prepare_inputs(ctx, execution) -> None:
        """点心在生成时锁定面板（gcsim newSnack 的 Snapshot），拾取（18 帧后）时才判定爆炸或治疗。"""
        if (execution.actor == ctx.owner and getattr(execution.action, 'key', '') == 'snack'
                and execution.snapshot is None and ctx.frame == execution.start):
            ctx.freeze_stats(execution)

    def sample_cast(ctx, execution) -> None:
        nonlocal cloud_travel, skip_ticks, particles_left
        key = getattr(execution.action, 'key', '')
        if key == 'skill':
            params = execution.action.params
            cloud_travel = parse_frames(params, 'travel', CLOUD_TRAVEL, CLOUD_TRAVEL_MAX)
            skip_ticks = parse_frames(params, 'skip_ticks', 0)
            particles_left = SKILL_PARTICLES
            schedule_c1(ctx, execution.start)
        elif key == 'skill_cancel':
            stop_dreamdrifter(ctx, None)

    def configure_period(ctx, execution, effect, period) -> None:
        if effect.effect_id == 'yumemizukimizuki.cloud':
            period.first += SKIP_TICK_FRAMES * skip_ticks
            period.count = None

    def allow_tick(ctx, effect) -> bool:
        if effect.effect_id != 'yumemizukimizuki.cloud':
            return True
        return ctx.state is not None and ctx.state.dreamdrifter_active

    def resolved(ctx, execution, skill) -> None:
        """战技伤害（施放与持续攻击）命中产 1 个风元素微粒：每 0.5 秒至多一次，每次施放至多 4 个（gcsim）。"""
        nonlocal particles_left
        source = skill.source
        if (source is None or source.character_id != ctx.owner or source.key not in ('skill', 'cloud')
                or not execution.command.hit or particles_left <= 0 or not ctx.ready('particles')):
            return
        ctx.gate('particles', PARTICLE_ICD_FRAMES)
        particles_left -= 1
        ctx.particles(1, 'anemo')

    def before_switch(ctx) -> None:
        if ctx.active_id == ctx.owner:
            stop_dreamdrifter(ctx, '梦见月瑞希退场')

    def expire_state(ctx, key, target) -> bool:
        name = key.removeprefix('yumemizukimizuki.')
        if not key.startswith('yumemizukimizuki.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=3,
        resolve_action=resolve_action,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        cooldown_keys=COOLDOWN_KEYS,
        adjust_timing=adjust_timing,
        prepare_inputs=prepare_inputs,
        sample_cast=sample_cast,
        configure_period=configure_period,
        allow_tick=allow_tick,
        resolved=resolved,
        before_switch=before_switch,
        expire_state=expire_state,
    )
