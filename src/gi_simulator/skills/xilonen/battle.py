"""希诺宁的时间相关特例：刃轮巡猎动作映射、夜魂值消耗、采样减抗节奏、战技冷却、产球与退场。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (DEFINITION, C1_CONSUMPTION, DRAIN_INTERVAL, DRAIN_PER_TICK, SAMPLER_INTERVAL, SAMPLER_LINGER,
                         RHYTHM_FIRST, RHYTHM_LAST, RHYTHM_TICKS, PARTICLE_GATE_FRAMES, PARTICLES, SAMPLER_NAME)
from .mechanics import EXPIRY_KEYS, exit_blessing, expire_in_place, sampler_effects, samplers


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """夜魂加持期间普攻改为刃轮巡猎（四段）、战技改为结束加持；普通状态只有三段，第四次普攻重新从第一段开始。"""
    blessing = state is not None and state.blessing
    if key.startswith('normal_attack_'):
        n = int(key.rsplit('_', 1)[1])
        if blessing:
            return f'roller_attack_{n}'
        return 'normal_attack_1' if n == 4 else key
    if key == 'skill' and blessing:
        return 'skill_exit'
    return key


BLESSING_TIMINGS = ('plunge_collision', 'high_plunge')


def timing_key(state, key):
    """夜魂加持中的高空下落使用 gcsim 的 skillHighPlungeFrames（命中帧不变，下坠期间伤害提前到第 33 帧）。"""
    if state is not None and state.blessing and key in BLESSING_TIMINGS:
        return f'blessing_{key}'
    return key


def adjust_timing(ctx, key, previous, timing, origins):
    """转化采样至少两枚时爆发只有一次伤害（「欢兴」）。"""
    if key == 'burst' and origins.get('hit_frames') == 'builtin' and samplers(ctx.world)[0] >= 2:
        timing.hit_frames = timing.hit_frames[:1]


def apply_shred(ctx, elements):
    if elements:
        ctx.run_effects(ActionEffects(applied_effects=sampler_effects(ctx.world, elements, SAMPLER_LINGER)),
                        SAMPLER_NAME)


def report_consumption(ctx, amount):
    """把夜魂值消耗通知全队（如玛薇卡转化为战意）。"""
    if amount > 0:
        from gi_simulator.models.events import NightsoulConsumeEvent
        ctx.run_effects(ActionEffects(emitted_events=[NightsoulConsumeEvent(source_id=ctx.owner, amount=amount)]),
                        '夜魂值消耗')


def end_blessing(ctx):
    if exit_blessing(ctx.world):
        ctx.version('blessing')
        ctx.cooldown('skill', ctx.frame + round(DEFINITION.named_parameter('skill_cooldown', ctx.state.skill_level) * 60))


def start_blessing(ctx):
    """夜魂加持：每 6 帧消耗 0.5 点夜魂值（一命 -30%），耗尽时结束；期间每 18 帧施加岩元素采样减抗。"""
    version = ctx.version('blessing')
    per_tick = DRAIN_PER_TICK * (1 - C1_CONSUMPTION / 100 if _cons(ctx) >= 1 else 1)
    converted, elements = samplers(ctx.world)
    geo = 'geo' in elements and converted < 3 and _cons(ctx) < 2

    def alive():
        return ctx.current('blessing', version) and ctx.state.blessing

    def drain():
        if not alive():
            return
        before = ctx.state.nightsoul
        ctx.state.nightsoul = max(0.0, before - per_tick)
        report_consumption(ctx, before - ctx.state.nightsoul)
        if ctx.state.nightsoul < .001:
            end_blessing(ctx)
            return
        ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)

    def geo_sampler():
        if not alive() or ctx.state.samplers:
            return
        apply_shred(ctx, {'geo'})
        ctx.schedule(ctx.frame + SAMPLER_INTERVAL, geo_sampler)

    ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)
    if geo:
        geo_sampler()


def start_samplers(ctx):
    """全部采样激活 15 秒：每 18 帧施加对应元素减抗（二命时岩元素另行常驻）。"""
    version = ctx.version('samplers')
    _, elements = samplers(ctx.world)
    elements = {e for e in elements if not (e == 'geo' and _cons(ctx) >= 2)}

    def tick():
        if not ctx.current('samplers', version) or not ctx.state.samplers:
            return
        apply_shred(ctx, elements)
        ctx.schedule(ctx.frame + SAMPLER_INTERVAL, tick)
    tick()


def initialize(ctx, supplied):
    """二命：岩元素采样始终激活。"""
    if _cons(ctx) < 2 or 'geo' not in samplers(ctx.world)[1]:
        return

    def tick():
        apply_shred(ctx, {'geo'})
        ctx.schedule(ctx.frame + SAMPLER_INTERVAL, tick)
    ctx.schedule(ctx.frame, tick)


def state_event(ctx, event):
    if event.key == 'xilonen.blessing' and event.operation == 'refresh':
        start_blessing(ctx)
    elif event.key == 'xilonen.samplers' and event.operation == 'refresh':
        start_samplers(ctx)
    elif event.key == 'xilonen.blessing' and event.operation == 'clear':
        ctx.version('blessing')
        ctx.cooldown('skill', ctx.frame + round(DEFINITION.named_parameter('skill_cooldown', ctx.state.skill_level) * 60))
    return False


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'xilonen.rhythm':
        period.first = RHYTHM_FIRST
        period.interval = (RHYTHM_LAST - RHYTHM_FIRST) / (RHYTHM_TICKS - 1)
        period.count = RHYTHM_TICKS


def resolved(ctx, execution, skill):
    source = skill.source
    if (source is not None and source.character_id == ctx.owner and source.key == 'skill'
            and ctx.ready('particles')):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(PARTICLES, 'geo')


def before_switch(ctx):
    if ctx.state is not None and ctx.state.blessing and ctx.active_id == ctx.owner:
        end_blessing(ctx)
        ctx.invalidate_state('xilonen.blessing')


def expire_state(ctx, key, target):
    name = key.removeprefix('xilonen.')
    if not key.startswith('xilonen.') or name not in EXPIRY_KEYS:
        return False
    if name == 'blessing':
        end_blessing(ctx)
        return True
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, resolve_action=resolve_action, adjust_timing=adjust_timing, timing_key=timing_key,
                         state_event=state_event, configure_period=configure_period, resolved=resolved,
                         initialize=initialize, before_switch=before_switch, expire_state=expire_state,
                         cooldown_keys={'skill_exit': 'skill_exit'},
                         talent_categories={**{f'roller_attack_{n}': 'normal' for n in range(1, 5)},
                                            'skill_exit': 'skill', 'rhythm_heal': 'burst'})
