"""艾尔海森的时间相关特例：光幕攻击触发与限频、突破一、一命、产球、爆发后产生琢光镜、琢光镜消失与退场清空。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (DEFINITION, BURST_NAME, MIRROR_NAME, INFUSION_DAMAGE_TYPES, A1_INTERVAL, C1_REDUCTION,
                         C1_INTERVAL, BURST_MIRROR_FRAME, PARTICLE_GATE_FRAMES, LOW_PLUNGE_PARAMS,
                         SHORT_PLUNGE_SKIP)
from .mechanics import (PROJECTIONS, burst_mirrors, clear_mirrors, expire_in_place, gain_mirrors, mirror_decay,
                        record_rule)

TALENT_CATEGORIES = {**{key: 'skill' for key in PROJECTIONS}, 'burst_mirrors': 'burst'}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _frames(seconds):
    return round(seconds * 60)


def short_plunge(timing, origins):
    """gcsim ``lowPlungeAl`` 的 ``short``：命中、时长与衔接帧各减 20 帧。"""
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [max(0.0, f - SHORT_PLUNGE_SKIP) for f in timing.hit_frames]
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = max(0.0, timing.duration_frames - SHORT_PLUNGE_SKIP)
    for transition, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{transition}') == 'builtin':
            timing.transition_frames[transition] = max(0.0, value - SHORT_PLUNGE_SKIP)


def battle_adapter():
    def gain(ctx, count, reason):
        effects = ActionEffects()
        gain_mirrors(ctx.world, effects, count, reason)
        ctx.run_effects(effects, MIRROR_NAME)

    def projection(ctx):
        """在场且持有琢光镜时，普攻、重击或下落攻击命中触发光幕攻击（1.6 秒一次）。"""
        state = ctx.state
        if ctx.active_id != ctx.owner or not state.mirrors or not ctx.ready('projection'):
            return
        ctx.gate('projection', _frames(DEFINITION.named_parameter('projection_interval', 10)), inclusive=True)
        count = state.mirrors
        ctx.schedule(ctx.frame, lambda: ctx.start_action(f'projection_{count}'))

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or ctx.state is None:
            return
        if source.key in PROJECTIONS:
            if ctx.ready('particles'):
                ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
                ctx.particles(1, 'dendro')
            if _cons(ctx) >= 1 and ctx.ready('c1'):
                ctx.gate('c1', _frames(C1_INTERVAL), inclusive=True)
                ctx.reduce_cooldown('skill', _frames(C1_REDUCTION))
                record_rule('c1', True, '光幕攻击命中：共相·理式摹写冷却缩短', frames=_frames(C1_REDUCTION))
            return
        if skill.damage_type not in INFUSION_DAMAGE_TYPES:
            return
        # 突破一先于本次光幕攻击判定（gcsim 回调顺序）。
        if skill.damage_type in ('charged', 'plunge') and ctx.member.character.ascension >= 1 and ctx.ready('a1'):
            ctx.gate('a1', _frames(A1_INTERVAL), inclusive=False)
            record_rule('a1', True, '重击或下落攻击命中：产生琢光镜')
            gain(ctx, 1, 'a1')
        projection(ctx)

    def sample_cast(ctx, execution):
        if getattr(execution.action, 'key', '') != 'burst':
            return
        start = execution.start

        def regenerate():
            state = ctx.state
            if ctx.active_id != ctx.owner:
                if state.burst_mirrors:
                    record_rule('burst', False, '艾尔海森不在场：不产生琢光镜', pending=state.burst_mirrors)
                state.burst_mirrors = 0
                return
            effects = ActionEffects()
            burst_mirrors(ctx.world, effects, _cons(ctx))
            ctx.run_effects(effects, f'{BURST_NAME}·{MIRROR_NAME}')
        ctx.schedule(start + BURST_MIRROR_FRAME, regenerate)

    def adjust_timing(ctx, key, previous, timing, origins):
        """爆发伤害次数为 4 + 2 × 施放时的琢光镜数量；``low_plunge[short=1]`` 整体提前 20 帧。"""
        if key == 'burst' and origins.get('hit_frames') == 'builtin' and ctx.state is not None:
            hits = int(DEFINITION.named_parameter(f'burst_hits_{ctx.state.mirrors}', 10))
            timing.hit_frames = timing.hit_frames[:hits]
        elif key == 'low_plunge':
            if ctx.action_params.get('collision', 0):
                # 长按战技后的低空下落（gcsim lowPlungeAl）没有下坠期间伤害；碰撞只在闲云仙力助推的下落中出现。
                raise ValueError('alhaitham.low_plunge: the plunge after a held skill has no collision hit')
            if ctx.action_params.get('short', 0) > 0:
                short_plunge(timing, origins)

    def before_switch(ctx):
        """艾尔海森退场时琢光镜全部消失。"""
        if ctx.active_id != ctx.owner or ctx.state is None or not ctx.state.mirrors:
            return
        clear_mirrors(ctx.world, 'switch')
        ctx.state_event(StateEvent(source_id=ctx.owner, key='alhaitham.mirror', operation='clear'))

    def expire_state(ctx, key, target):
        if key == 'alhaitham.mirror':
            if expire_in_place(ctx.world, 'mirror'):
                ctx.state_event(StateEvent(source_id=ctx.owner, key=key, operation='refresh', duration=mirror_decay()))
            return True
        if key == 'alhaitham.c6':
            expire_in_place(ctx.world, 'c6')
            return True
        return False

    return BattleAdapter(normal_count=5, resolved=resolved, sample_cast=sample_cast, adjust_timing=adjust_timing,
                         before_switch=before_switch, expire_state=expire_state, talent_categories=TALENT_CATEGORIES,
                         action_params={'low_plunge': LOW_PLUNGE_PARAMS})
