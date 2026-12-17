"""Furina's trigger gates, alignment-dependent timing and summon lifetimes."""
from gi_simulator.battle.hooks import BattleAdapter
from .models import FurinaTriggers
from .mechanics import expire_window_in_place, singer_interval_multiplier, grant_fanfare, fanfare_cap
from .definition import (parameter, C4_INTERVAL, C6_HEAL_DURATION, C6_TRIGGER_INTERVAL,
                         PARTICLE_GATE_FRAMES, PARTICLE_COUNT, ARKHE_DELAY_FRAMES,
                         CHARGED_AFTER_NORMAL_FRAMES, PASSIVE_HEAL_DURATION)


def timing_key(state, key):
    return 'skill_pneuma' if state is not None and key == 'skill' and state.alignment == 'pneuma' else key


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'charged_attack' and previous == 'normal':
        if origins.get('duration_frames') == 'builtin': timing.duration_frames -= CHARGED_AFTER_NORMAL_FRAMES
        if origins.get('hit_frames') == 'builtin': timing.hit_frames = [h - CHARGED_AFTER_NORMAL_FRAMES for h in timing.hit_frames]
        for transition in timing.transition_frames:
            if origins.get('transition_frames.' + transition) == 'builtin': timing.transition_frames[transition] -= CHARGED_AFTER_NORMAL_FRAMES


# gcsim：沙龙成员在发动攻击时扣血并确定增伤人数，攻击飞行这些帧后才命中。
# periods 的首跳已按发动时刻填写，timings.json 中各成员动作的 hit_frames 即飞行帧数。
SALON_KEYS = ('chevalmarin', 'usher', 'crabaletta')


def burst_iframe(ctx):
    """当前场上角色是否正在元素爆发动画（无敌帧）中。"""
    front = ctx.foreground
    if front is None or front.actor != ctx.active_id or not front.key.startswith('burst'):
        return None
    return front.actor if front.start <= ctx.frame < front.end else None


# gcsim 在施放时就按当时的生命值上限算好这些动作的 FlatDmg，命中时只读取其余加成。
CAST_HP_KEYS = ('skill', 'burst', 'low_plunge', 'high_plunge')
CAST_HP = 'furina.cast_hp'


def capture_hp(ctx, execution):
    """记录芙宁娜此刻的生命值上限，供该动作命中时计算基础伤害。"""
    from gi_simulator.engine.member_stats import resolve_member_stats
    execution.cursors[CAST_HP] = resolve_member_stats(ctx.world, ctx.index)['hp']


def launch_salon(ctx, execution):
    """沙龙成员发动攻击：此刻扣除半血以上队友（无敌帧中的场上角色除外）的生命值，并记录增伤人数。"""
    from gi_simulator.engine.health import settle_health
    from gi_simulator.models.actions import ActionEffects
    from .mechanics import salon_health_cost, salon_member_count
    key = getattr(execution.action, 'key', '')
    world = ctx.world
    count = salon_member_count(world)
    world.character_inputs[ctx.owner] = FurinaTriggers(iframe_id=burst_iframe(ctx))
    changes = salon_health_cost(world, ctx.state, key)
    effects = ActionEffects()
    for event in settle_health(world, changes, effects) if changes else ():
        ctx.log('health', **event.model_dump(exclude={'source_id'}))
    execution.cursors['furina.salon'] = count
    capture_hp(ctx, execution)
    if effects.state_events or effects.energy_events or effects.applied_effects:
        # 在本动作结算完之后同帧处理扣血引起的效果（例如气氛值），不打断本动作的上下文。
        def settle():
            ctx.run_effects(effects, key)
            capture_hp(ctx, execution)  # gcsim 扣血及其触发的加成都生效后才读取生命值上限
        ctx.schedule(ctx.frame, settle)


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') in SALON_KEYS:
        launch_salon(ctx, execution)


def prepare_inputs(ctx, execution):
    key = getattr(execution.action, 'key', '')
    own = execution.actor == ctx.owner
    if own and key in CAST_HP_KEYS and ctx.frame == execution.start and CAST_HP not in execution.cursors:
        # 排在动作起点的施放触发（装备、元素共鸣等）之后同帧读取。
        ctx.schedule(ctx.frame, lambda: capture_hp(ctx, execution))
    launched = execution.cursors.get('furina.salon') if key in SALON_KEYS else None
    ctx.world.character_inputs[ctx.owner] = FurinaTriggers(
        arkhe_ready=(execution.background and key == 'arkhe') or ctx.ready('arkhe'),
        c4_ready=ctx.ready('c4'), c6_ready=ctx.ready('c6'),
        salon_drained=launched is not None, salon_count=launched,
        cast_hp=execution.cursors.get(CAST_HP) if own else None)


def prepare_hit(ctx, execution, hit):
    execution.cursors[f'furina.c6:{ctx.owner}'] = ctx.state.c6_remaining


def after_hit(ctx, execution):
    before = execution.cursors.get(f'furina.c6:{ctx.owner}')
    if before is not None and ctx.state.c6_remaining < before: ctx.gate('c6', C6_TRIGGER_INTERVAL * 60, inclusive=True)


def resolved(ctx, execution, skill):
    key = skill.source.key if skill.source else ''
    if key in ('usher', 'chevalmarin', 'crabaletta') and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(PARTICLE_COUNT, 'hydro')
    if skill.damage_type == 'normal' and key != 'arkhe' and ctx.ready('arkhe'):
        ctx.gate('arkhe', parameter('arkhe_interval', 1) * 60, inclusive=True)
        ctx.schedule(ctx.frame + ARKHE_DELAY_FRAMES, lambda: ctx.start_action('arkhe'))


# gcsim internal/characters/furina/burst.go:25-26,52-73（估计值）：
# 生命值变化 6 帧后转为气氛值，并于 +1 帧开启 35 帧防抖状态（fanfareDebounceKey）；
# 窗口内（含到期当帧，StatusIsActive 为真、StatusDuration 为 0）延迟至窗口结束帧一并结算。
FANFARE_GAIN_DELAY = 6
FANFARE_DEBOUNCE_FRAMES = 30 + FANFARE_GAIN_DELAY - 1


def initialize(ctx, supplied):
    if ctx.state is not None:
        ctx.state.defer_fanfare = True


def queue_fanfare(ctx, debounce):
    """结算待定的气氛值：窗口外 6 帧后，窗口内在窗口结束时。``debounce`` 为本场战斗的窗口结束帧。"""
    from gi_simulator.models.constellations import constellation_level
    points, ctx.state.fanfare_pending = ctx.state.fanfare_pending, 0
    if ctx.frame <= debounce['end']:
        delay = debounce['end'] - ctx.frame
    else:
        delay = FANFARE_GAIN_DELAY
        if not debounce['queued']:
            debounce['queued'] = True

            def open_window():
                debounce['end'], debounce['queued'] = ctx.frame + FANFARE_DEBOUNCE_FRAMES, False
            ctx.schedule(ctx.frame + 1, open_window)

    def apply():
        state = ctx.state
        if state.burst_active:
            cons = constellation_level(ctx.member.character, ctx.member.constellation)
            grant_fanfare(state, cons, points, fanfare_cap(state, cons))
    ctx.schedule(ctx.frame + delay, apply)


def state_event(ctx, event, debounce=None):
    if event.key == 'fanfare_pending':
        queue_fanfare(ctx, debounce)
        return True
    if event.operation in ('activate', 'refresh') and event.key == 'energy': ctx.gate('c4', C4_INTERVAL * 60, inclusive=True)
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
    if effect.effect_id == 'furina.passive_tick' and previous and previous['end'] > ctx.frame:
        # 停不了的圆舞（gcsim internal/characters/furina/asc.go:40-67）：
        # 再次溢出治疗只把 4 秒状态刷新，治疗仍按首次触发起每 2 秒一次；
        # 状态在到期当帧仍有效（StatusIsActive），故以 priority=2 晚于同帧的治疗跳到期。
        previous['end'] = ctx.frame + round(PASSIVE_HEAL_DURATION * 60)
        ctx.schedule(previous['end'], lambda: ctx.expire_period(effect.effect_id, previous), priority=2)
        return True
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
    debounce = {'end': -1, 'queued': False}  # 每场战斗独立的气氛值合并窗口
    return BattleAdapter(normal_count=4, timing_key=timing_key, adjust_timing=adjust_timing,
        prepare_inputs=prepare_inputs, prepare_hit=prepare_hit, after_hit=after_hit, resolved=resolved,
        state_event=lambda ctx, event: state_event(ctx, event, debounce), expire_state=expire_state,
        refresh_period=refresh_period, allow_tick=allow_tick, expire_period=expire_period, initialize=initialize,
        sample_cast=sample_cast)
