"""旅行者·风的时间相关特例：战技长按切割/爆风与元素转化、爆发锁面板 9 段与元素转化、突破一风刃与产球。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.skills.traveler import NORMAL_COUNT, by_variant
from .definition import (
    A1_HITMARK_AETHER,
    A1_HITMARK_LUMINE,
    ABSORB_PRIORITY,
    BURST_ABSORB_INTERVAL,
    BURST_ABSORB_START,
    BURST_FIRST_TICK,
    BURST_HITMARK_AETHER,
    BURST_HITMARK_LUMINE,
    BURST_TICKS,
    BURST_TICK_INTERVAL,
    DEFINITION,
    SKILL_ABSORB_FIRST_CHECK,
    SKILL_ABSORB_INTERVAL_FRAMES,
    SKILL_HOLD_COOLDOWN_OFFSET,
    SKILL_HOLD_FIRST_TICK,
    SKILL_HOLD_STORM_OFFSET,
    SKILL_HOLD_TICK_INTERVAL,
    SKILL_HOLD_TRANSITION_EXTRA,
    SKILL_PARAMS,
    SKILL_PARTICLES_HOLD_BASE,
    SKILL_PARTICLES_HOLD_EXTRA_CHANCE,
    SKILL_PARTICLES_PRESS,
    SKILL_PARTICLE_ICD_FRAMES,
)
from .mechanics import (
    EXPIRY_KEYS,
    absorb_burst_in_place,
    absorb_skill_in_place,
    expire_in_place,
    parse_hold_ticks,
)

ACTION_PARAMS = {'skill_hold': SKILL_PARAMS}
TALENT_CATEGORIES = {
    'vortex_absorb': 'skill',
    'tornado_tick': 'burst',
    'tornado_absorb': 'burst',
    'wind_blade': 'normal',
    'a4_heal': 'skill',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _talent_level(ctx, slot: str) -> int:
    attr = {'combat1': 'normal', 'combat2': 'skill', 'combat3': 'burst'}[slot]
    base = getattr(ctx.member.talents, attr) if ctx.member.talents is not None else 10
    return DEFINITION.talent_level(slot, base, _cons(ctx), 'base')


def _hold_hit_frames(hold_ticks: int) -> tuple[list[int], int]:
    cut_frames: list[int] = []
    tick = SKILL_HOLD_FIRST_TICK
    for i in range(hold_ticks):
        cut_frames.append(tick)
        tick += SKILL_HOLD_TICK_INTERVAL
        if i == 1:
            tick += SKILL_HOLD_TRANSITION_EXTRA
    storm_frame = tick - SKILL_HOLD_TICK_INTERVAL + SKILL_HOLD_STORM_OFFSET
    return cut_frames, storm_frame


def adjust_timing(ctx, key, previous, timing, origins):
    if key != 'skill_hold':
        return
    hold_ticks = parse_hold_ticks(ctx.action_params)
    cut_frames, storm_frame = _hold_hit_frames(hold_ticks)
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [float(f) for f in (*cut_frames, storm_frame)]

    skill_level = _talent_level(ctx, 'combat2')
    cd_param = 'skill_cooldown_max' if hold_ticks >= 2 else 'skill_cooldown_base'
    cd_frames = round(DEFINITION.named_parameter(cd_param, skill_level) * 60)
    if origins.get('cooldown_frames') in (None, 'builtin'):
        timing.cooldown_frames = float(cd_frames)
    if origins.get('cooldown_start_frame') in (None, 'builtin'):
        timing.cooldown_start_frame = float(storm_frame - SKILL_HOLD_COOLDOWN_OFFSET)

    is_aether = by_variant(ctx.member, lumine=False, aether=True)
    if is_aether:
        duration = float(storm_frame + 44)
        transitions = {
            'normal': float(storm_frame + 44),
            'charged': float(storm_frame + 44),
            'skill': float(storm_frame + 44),
            'burst': float(storm_frame + 44),
            'dash': float(storm_frame),
            'jump': float(storm_frame),
            'swap': float(storm_frame + 35),
        }
    else:
        duration = float(storm_frame + 30)
        transitions = {
            'normal': float(storm_frame + 29),
            'charged': float(storm_frame + 30),
            'skill': float(storm_frame + 30),
            'burst': float(storm_frame + 30),
            'dash': float(storm_frame),
            'jump': float(storm_frame),
            'swap': float(storm_frame + 29),
        }
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = duration
    for target, val in transitions.items():
        if origins.get(f'transition_frames.{target}') in (None, 'builtin'):
            timing.transition_frames[target] = val


def expire_state(ctx, key, target):
    name = key.removeprefix('traveleranemo.')
    if not key.startswith('traveleranemo.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter() -> BattleAdapter:
    timers = {'skill': 0}
    burst_snap = None

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def sample_cast(ctx, execution):
        nonlocal burst_snap
        if execution.actor != ctx.owner or execution.background:
            return
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if state is None:
            return

        if key == 'normal_attack_5':
            if ctx.member.character.ascension >= 1:
                a1_hitmark = by_variant(ctx.member, lumine=A1_HITMARK_LUMINE, aether=A1_HITMARK_AETHER)
                ctx.schedule(execution.start + a1_hitmark, lambda: ctx.start_action('wind_blade'))
            return

        if key == 'skill_hold':
            hold_ticks = parse_hold_ticks(getattr(execution.action, 'params', {}))
            cut_frames, storm_frame = _hold_hit_frames(hold_ticks)
            timers['skill'] += 1
            token = timers['skill']
            skill_level = _talent_level(ctx, 'combat2')
            max_checks = storm_frame // SKILL_ABSORB_INTERVAL_FRAMES

            def check_skill_absorb(count: int):
                if token != timers['skill'] or ctx.state is None or ctx.state.skill_absorbed is not None:
                    return
                if count >= max_checks:
                    return
                present = ctx.absorbable_elements_around_player
                elem = next((e for e in ABSORB_PRIORITY if e in present), None)
                if elem is not None:
                    absorb_skill_in_place(ctx.state, elem)
                    ctx.log('traveleranemo_skill_absorb', element=elem)
                    return
                ctx.schedule(ctx.frame + SKILL_ABSORB_INTERVAL_FRAMES, lambda: check_skill_absorb(count + 1))

            ctx.schedule(execution.start + SKILL_ABSORB_FIRST_CHECK, lambda: check_skill_absorb(0))

            for i, frame in enumerate(cut_frames):
                part = 0 if i < 2 else 1

                def fire_cut_absorb(p=part):
                    if token == timers['skill'] and ctx.state is not None and ctx.state.skill_absorbed is not None:
                        action = DEFINITION.action('vortex_absorb', skill_level, 'final').model_copy(
                            update={'params': {'part': p}}
                        )
                        ctx.start_action(action)

                ctx.schedule(execution.start + frame, fire_cut_absorb)

            storm_part = 3 if hold_ticks >= 2 else 2

            def fire_storm_absorb():
                if token == timers['skill'] and ctx.state is not None and ctx.state.skill_absorbed is not None:
                    action = DEFINITION.action('vortex_absorb', skill_level, 'final').model_copy(
                        update={'params': {'part': storm_part}}
                    )
                    ctx.start_action(action)

            ctx.schedule(execution.start + storm_frame, fire_storm_absorb)
            return

        if key == 'burst':
            version = ctx.version('burst')
            burst_snap = ctx.freeze_stats(execution)
            burst_level = _talent_level(ctx, 'combat3')
            start = execution.start
            burst_hitmark = by_variant(ctx.member, lumine=BURST_HITMARK_LUMINE, aether=BURST_HITMARK_AETHER)
            duration_frames = burst_hitmark + BURST_TICK_INTERVAL * (BURST_TICKS - 1)

            for i in range(BURST_TICKS):
                tick_frame = start + BURST_FIRST_TICK + BURST_TICK_INTERVAL * i

                def fire_tornado():
                    if not ctx.current('burst', version):
                        return
                    ctx.start_action(DEFINITION.action('tornado_tick', burst_level, 'final'), snapshot=burst_snap)

                def fire_tornado_absorb():
                    if not ctx.current('burst', version):
                        return
                    if ctx.state is not None and ctx.state.burst_absorbed is not None:
                        ctx.start_action(
                            DEFINITION.action('tornado_absorb', burst_level, 'final'), snapshot=burst_snap
                        )

                ctx.schedule(tick_frame, fire_tornado)
                ctx.schedule(tick_frame, fire_tornado_absorb)

            max_checks = duration_frames // BURST_ABSORB_INTERVAL

            def check_burst_absorb(count: int):
                if not ctx.current('burst', version) or ctx.state is None or ctx.state.burst_absorbed is not None:
                    return
                if count >= max_checks:
                    return
                present = ctx.absorbable_elements_around_player
                elem = next((e for e in ABSORB_PRIORITY if e in present), None)
                if elem is not None:
                    absorb_burst_in_place(ctx.state, elem)
                    ctx.log('traveleranemo_burst_absorb', element=elem)
                    return
                ctx.schedule(ctx.frame + BURST_ABSORB_INTERVAL, lambda: check_burst_absorb(count + 1))

            ctx.schedule(start + BURST_ABSORB_START, lambda: check_burst_absorb(0))

            def expire_burst():
                if not ctx.current('burst', version):
                    return
                expire_in_place(ctx.world, 'burst')
                ctx.log('state_expire', key='traveleranemo.burst', target_id=None)

            ctx.schedule(start + duration_frames, expire_burst, priority=2)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or not execution.command.hit:
            return
        if source.key == 'skill_initial_storm':
            if ctx.ready('press_particle'):
                ctx.gate('press_particle', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
                ctx.particles(SKILL_PARTICLES_PRESS, 'anemo')
        elif source.key == 'skill_max_storm':
            if ctx.ready('hold_particle'):
                ctx.gate('hold_particle', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
                count = SKILL_PARTICLES_HOLD_BASE + (
                    1 if ctx.random() < SKILL_PARTICLES_HOLD_EXTRA_CHANCE else 0
                )
                ctx.particles(count, 'anemo')

    return BattleAdapter(
        normal_count=NORMAL_COUNT,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        expire_state=expire_state,
    )
