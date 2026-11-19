"""Furina's trigger gates, alignment-dependent timing and summon lifetimes."""
from gi_simulator.battle.hooks import BattleAdapter
from .models import FurinaTriggers
from .mechanics import expire_window_in_place, singer_interval_multiplier
from .definition import (parameter, C4_INTERVAL, C6_HEAL_DURATION, C6_TRIGGER_INTERVAL,
                         PARTICLE_GATE_FRAMES, PARTICLE_COUNT, ARKHE_DELAY_FRAMES,
                         CHARGED_AFTER_NORMAL_FRAMES)


def timing_key(state, key):
    return 'skill_pneuma' if state is not None and key == 'skill' and state.alignment == 'pneuma' else key


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'charged_attack' and previous == 'normal':
        if origins.get('duration_frames') == 'builtin': timing.duration_frames -= CHARGED_AFTER_NORMAL_FRAMES
        if origins.get('hit_frames') == 'builtin': timing.hit_frames = [h - CHARGED_AFTER_NORMAL_FRAMES for h in timing.hit_frames]
        for transition in timing.transition_frames:
            if origins.get('transition_frames.' + transition) == 'builtin': timing.transition_frames[transition] -= CHARGED_AFTER_NORMAL_FRAMES


def prepare_inputs(ctx, execution):
    ctx.world.character_inputs[ctx.owner] = FurinaTriggers(
        arkhe_ready=(execution.background and getattr(execution.action, 'key', '') == 'arkhe') or ctx.ready('arkhe'),
        c4_ready=ctx.ready('c4'), c6_ready=ctx.ready('c6'))


def prepare_hit(ctx, execution, hit):
    execution.cursors[f'furina.c6:{ctx.owner}'] = ctx.state.c6_remaining


def after_hit(ctx, execution):
    before = execution.cursors.get(f'furina.c6:{ctx.owner}')
    if before is not None and ctx.state.c6_remaining < before: ctx.gate('c6', C6_TRIGGER_INTERVAL * 60)


def resolved(ctx, execution, skill):
    key = skill.source.key if skill.source else ''
    if key in ('usher', 'chevalmarin', 'crabaletta') and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(PARTICLE_COUNT, 'hydro')
    if skill.damage_type == 'normal' and key != 'arkhe' and ctx.ready('arkhe'):
        ctx.gate('arkhe', parameter('arkhe_interval', 1) * 60)
        ctx.schedule(ctx.frame + ARKHE_DELAY_FRAMES, lambda: ctx.start_action('arkhe'))


def state_event(ctx, event):
    if event.operation in ('activate', 'refresh') and event.key == 'energy': ctx.gate('c4', C4_INTERVAL * 60)
    if event.key == 'alignment':
        salon_keys = ('usher', 'chevalmarin', 'crabaletta', 'singer_tick')
        end = max(((ctx.get_period('furina.' + k) or {}).get('end', 0) for k in salon_keys), default=0)
        for name in salon_keys: ctx.cancel_period('furina.' + name)
        if ctx.state.salon_active and end > ctx.frame:
            from gi_simulator.models.actions import PeriodicEffect
            from .actions import action
            keys = ('usher', 'chevalmarin', 'crabaletta') if ctx.state.alignment == 'ousia' else ('singer_tick',)
            for name in keys:
                effect = PeriodicEffect(effect_id='furina.' + name, source_id=ctx.owner, name=name,
                    target='enemy' if ctx.state.alignment == 'ousia' else 'active', duration=(end - ctx.frame) / 60,
                    action=action(name))
                if name == 'singer_tick':
                    from gi_simulator.engine.member_stats import resolve_member_stats
                    effect.interval_multiplier = singer_interval_multiplier(resolve_member_stats(ctx.world, ctx.index)['hp'])
                ctx.start_period(effect)
    return False


def expire_state(ctx, key, target):
    window = {'burst_active': 'burst', 'c6_remaining': 'c6'}.get(key)
    if window is None: return False
    expire_window_in_place(ctx.world, window)
    return True


def refresh_period(ctx, effect, previous):
    if effect.effect_id == 'furina.c6_healing_tick' and previous and previous['end'] > ctx.frame:
        previous['end'] += C6_HEAL_DURATION * 60
        ctx.state.c6_healing_duration = (previous['end'] - ctx.frame) / 60
        ctx.schedule(previous['end'], lambda: ctx.expire_period(effect.effect_id, previous), priority=0)
        return True
    if effect.effect_id.startswith('furina.'):
        ctx.assume('Furina salon intervals use measured means without travel/jitter sampling.')
    return False


def allow_tick(ctx, effect):
    if effect.effect_id.startswith('furina.'):
        if effect.action.key in ('usher', 'chevalmarin', 'crabaletta'):
            return ctx.state.salon_active and ctx.state.alignment == 'ousia'
        if effect.action.key == 'singer_tick': return ctx.state.salon_active and ctx.state.alignment == 'pneuma'
    return True


def expire_period(ctx, key):
    window = {'furina.c6_healing_tick': 'c6_healing', 'furina.passive_tick': 'passive_healing',
              'furina.usher': 'salon', 'furina.singer_tick': 'salon'}.get(key)
    if window is not None: expire_window_in_place(ctx.world, window)


def battle_adapter():
    return BattleAdapter(normal_count=4, timing_key=timing_key, adjust_timing=adjust_timing,
        prepare_inputs=prepare_inputs, prepare_hit=prepare_hit, after_hit=after_hit, resolved=resolved,
        state_event=state_event, expire_state=expire_state, refresh_period=refresh_period,
        allow_tick=allow_tick, expire_period=expire_period)
