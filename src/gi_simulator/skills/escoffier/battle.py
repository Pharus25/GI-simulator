"""Timed sampling, recovery counts and coordinated attacks."""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (C6_INTERVAL, COLD_STORAGE_TICKS, RECOVERY_DURATION, RECOVERY_INTERVAL,
                         C4_RECOVERY_EXTENSION, ARKHE_HITMARK_FRAMES)


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') == 'skill':
        schedule_arkhe(ctx, execution)
    if getattr(execution.action, 'key', '') == 'recovery_tick':
        from gi_simulator.engine.member_stats import resolve_member_stats
        probability = resolve_member_stats(ctx.world, ctx.index)['crit_rate']
        ctx.state.c4_mode = 'triggered' if ctx.state.c4_remaining and ctx.random() < probability else 'none'


def observe_hit(ctx, execution, skill):
    if skill.damage_type in ('normal', 'charged', 'plunge') and execution.actor == ctx.active_id:
        if ctx.state.c6_remaining and ctx.ready('c6'):
            ctx.gate('c6', C6_INTERVAL * 60, inclusive=True)
            def launch():
                if ctx.state.c6_remaining:
                    ctx.state.c6_ready = True
                    ctx.start_action('c6_followup')
            ctx.schedule(ctx.frame, launch)


def schedule_arkhe(ctx, execution):
    """点按战技后固定帧唤出流涌之刃；冷却在出手时判定并开始计算。"""
    from .definition import parameter
    level = execution.action.level

    def summon():
        if not ctx.ready('arkhe'):
            return
        ctx.gate('arkhe', parameter('arkhe_interval', level) * 60, inclusive=True)
        ctx.start_action('arkhe')
    ctx.schedule(execution.start + ARKHE_HITMARK_FRAMES, summon)


def configure_period(ctx, execution, effect, period):
    timing = execution.timing
    if effect.effect_id == 'escoffier.cold_storage':
        if period.count is None: period.count = COLD_STORAGE_TICKS
    if effect.effect_id == 'escoffier.recovery':
        from gi_simulator.models.constellations import constellation_level
        # 首次延迟与间隔来自 timings.json 的 periods['escoffier.recovery']。
        if period.count is None:
            extension = C4_RECOVERY_EXTENSION if constellation_level(ctx.member.character, ctx.member.constellation) >= 4 else 0
            period.count = int((RECOVERY_DURATION + extension) / RECOVERY_INTERVAL)


def report(ctx, execution, report):
    from gi_simulator.models.events import StateEvent
    for key, duration in getattr(report, 'activated_durations', {}).items():
        marker = f'report:{ctx.owner}:{key}'
        if marker not in execution.cursors:
            execution.cursors[marker] = 1
            ctx.state_event(StateEvent(source_id=ctx.owner, key='escoffier.' + key, operation='refresh', duration=duration))


def expire_state(ctx, key, target):
    field = {'escoffier.c2': 'c2_stacks', 'escoffier.c4': 'c4_remaining', 'escoffier.c6': 'c6_remaining'}.get(key)
    if field is None: return False
    setattr(ctx.state, field, 0)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=3, sample_cast=sample_cast, observe_hit=observe_hit,
                         configure_period=configure_period, report=report, expire_state=expire_state)
