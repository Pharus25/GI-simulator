"""千织的时间相关特例：战技点按/长按、人偶「袖」与「绢」定时攻击、产球、突破一窗口（织锦/裁锦）、
突破二岩造物监测、二命/四命/六命冷却与追击延迟。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.extensions.registry import character_registration
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A1_WINDOW_DURATIONS,
    A1_WINDOW_STARTS,
    A4_NAME,
    BURST_SNAPSHOT_FRAME,
    C2_DURATION_FRAMES,
    C2_INTERVAL_FRAMES,
    C6_SKILL_CDR,
    CONSTRUCT_SOURCE_DURATIONS,
    KINU_ATTACK_DELAY,
    KINU_FIRST_TICK,
    PARTICLE_DOUBLE_CHANCE,
    PARTICLE_GATE_FRAMES,
    SKILL_CD_STARTS,
    SKILL_PARAMS,
    A1_TAPESTRY_DELAY,
    TAMOTO_ATTACK_DELAY,
    TAMOTO_CONSTRUCT_CHECK_INTERVAL,
    TAMOTO_CONSTRUCT_FIRST_TICK,
    TAMOTO_DURATION_FRAMES,
    TAMOTO_FIRST_TICK,
    TAMOTO_INTERVAL,
)
from .mechanics import (
    EXPIRY_KEYS,
    NORMALS,
    a4_effect,
    expire_in_place,
    has_other_geo_member,
    record_rule,
    trigger_a1_tailoring,
)

ACTION_PARAMS = {'skill': SKILL_PARAMS, 'skill_hold': SKILL_PARAMS}
TALENT_CATEGORIES = {
    'skill_recast': 'skill',
    'tamoto': 'skill',
    'tamoto_construct': 'skill',
    'a1_tapestry': 'skill',
    'kinu': 'skill',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key: str) -> str:
    if state is not None and getattr(state, 'a1_window', False) and key in ('skill', 'skill_hold'):
        return 'skill_recast'
    return key


def battle_adapter():
    constructs: dict[str, int] = {}

    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def has_active_construct(frame: int) -> bool:
        expired = [k for k, end in constructs.items() if frame >= end]
        for k in expired:
            del constructs[k]
        return bool(constructs)

    def adjust_timing(ctx, key, previous, timing, origins):
        if key == 'skill' and ctx.action_params.get('hold', 0) == 1:
            from gi_simulator.battle.timing import load_battle_timings
            hold_timing = load_battle_timings().actions.get('chiori.skill_hold')
            if hold_timing is not None:
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = hold_timing.duration_frames
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = list(hold_timing.hit_frames)
                if origins.get('effect_frame') == 'builtin':
                    timing.effect_frame = hold_timing.effect_frame
                if origins.get('cooldown_start_frame') == 'builtin':
                    timing.cooldown_start_frame = hold_timing.cooldown_start_frame
                for t_key, t_val in hold_timing.transition_frames.items():
                    if origins.get(f'transition_frames.{t_key}', 'builtin') == 'builtin':
                        timing.transition_frames[t_key] = t_val

    def _schedule_tamoto(ctx, action_key: str, version_key: str, first_tick: int) -> int:
        ver = ctx.version(version_key)
        spawn_frame = ctx.frame
        if action_key == 'tamoto':
            ctx.state.tamoto_active = True
        else:
            ctx.state.tamoto_construct_active = True

        tick = first_tick
        while tick < TAMOTO_DURATION_FRAMES:
            hit_frame = spawn_frame + tick + TAMOTO_ATTACK_DELAY
            ctx.schedule(
                hit_frame,
                lambda v=ver, ak=action_key, vk=version_key: (
                    ctx.start_action(ak) if ctx.current(vk, v) else None
                ),
            )
            tick += TAMOTO_INTERVAL

        def on_expire(v=ver, ak=action_key, vk=version_key):
            if not ctx.current(vk, v) or ctx.state is None:
                return
            if ak == 'tamoto':
                ctx.state.tamoto_active = False
            else:
                ctx.state.tamoto_construct_active = False

        ctx.schedule(spawn_frame + TAMOTO_DURATION_FRAMES, on_expire)
        return ver

    def _start_construct_checker(ctx, skill_version: int, end_frame: int) -> None:
        def check():
            if not ctx.current('tamoto_1', skill_version) or ctx.frame >= end_frame:
                return
            if ctx.state is not None and ctx.state.tamoto_construct_active:
                return
            if has_active_construct(ctx.frame):
                _schedule_tamoto(ctx, 'tamoto_construct', 'tamoto_2', TAMOTO_CONSTRUCT_FIRST_TICK)
                return
            ctx.schedule(ctx.frame + TAMOTO_CONSTRUCT_CHECK_INTERVAL, check)

        check()

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        state = ctx.state
        if state is None:
            return
        start = execution.start
        asc = ctx.member.character.ascension
        cons = _cons(ctx)

        if key in ('skill', 'skill_hold'):
            hold = 1 if (key == 'skill_hold' or getattr(execution.action, 'params', {}).get('hold') == 1) else 0
            cd_start = SKILL_CD_STARTS[hold]
            a1_start = A1_WINDOW_STARTS[hold]
            a1_dur = A1_WINDOW_DURATIONS[hold]

            v1 = ctx.version('tamoto_1')

            def on_doll_spawn():
                if not ctx.current('tamoto_1', v1):
                    return
                new_v1 = _schedule_tamoto(ctx, 'tamoto', 'tamoto_1', TAMOTO_FIRST_TICK)
                c1_active = cons >= 1 and has_other_geo_member(ctx.world)
                if c1_active:
                    _schedule_tamoto(ctx, 'tamoto_construct', 'tamoto_2', TAMOTO_CONSTRUCT_FIRST_TICK)
                    if asc >= 4:
                        ctx.run_effects(ActionEffects(applied_effects=[a4_effect(ctx.index)]), A4_NAME)
                else:
                    ctx.state.tamoto_construct_active = False
                    _start_construct_checker(ctx, new_v1, ctx.frame + TAMOTO_DURATION_FRAMES)

            ctx.schedule(start + cd_start, on_doll_spawn)

            if asc >= 1:
                va1 = ctx.version('a1_window')

                def open_a1():
                    if not ctx.current('a1_window', va1) or ctx.state is None:
                        return
                    ctx.state.a1_window = True
                    ctx.state.a1_triggered = False

                    def expire_a1():
                        if not ctx.current('a1_window', va1) or ctx.state is None:
                            return
                        if ctx.state.a1_window and not ctx.state.a1_triggered and ctx.active_id == ctx.owner:
                            eff = ActionEffects()
                            trigger_a1_tailoring(ctx.member, ctx.state, eff)
                            ctx.run_effects(eff, A4_NAME)
                            if cons >= 6:
                                ctx.reduce_cooldown('skill', C6_SKILL_CDR * 60)
                        ctx.state.a1_window = False

                    ctx.schedule(ctx.frame + a1_dur, expire_a1)

                ctx.schedule(start + a1_start, open_a1)
            return

        if key == 'skill_recast':
            # 织锦强制切到下一名队友（gcsim 下一帧直接执行切人，不受切人冷却限制）。
            ctx.clear_swap_cooldown()
            if asc >= 1:
                ctx.version('a1_window')
                if cons >= 6:
                    ctx.reduce_cooldown('skill', C6_SKILL_CDR * 60)
            return

        if key in NORMALS or key == 'low_plunge':
            if asc >= 1 and state.a1_window and not state.a1_triggered:
                ctx.version('a1_window')
                if cons >= 6:
                    ctx.reduce_cooldown('skill', C6_SKILL_CDR * 60)
            return

        if key == 'burst' and cons >= 2:
            vc2 = ctx.version('c2')

            def start_c2():
                if not ctx.current('c2', vc2):
                    return
                tick = C2_INTERVAL_FRAMES
                while tick < C2_DURATION_FRAMES:
                    spawn_at = ctx.frame + tick
                    ctx.schedule(
                        spawn_at + KINU_FIRST_TICK + KINU_ATTACK_DELAY,
                        lambda v=vc2: ctx.start_action('kinu') if ctx.current('c2', v) else None,
                    )
                    tick += C2_INTERVAL_FRAMES

            ctx.schedule(start + BURST_SNAPSHOT_FRAME, start_c2)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key not in ('tamoto', 'tamoto_construct'):
            return
        if not ctx.ready('particles'):
            return
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        count = 2 if ctx.random() < PARTICLE_DOUBLE_CHANCE else 1
        ctx.particles(count, 'geo')

    def observe_hit(ctx, execution, skill):
        source = skill.source
        if source is None:
            return
        char_key = character_registration(source.character_id).key
        full_key = f'{char_key}.{source.key}'
        duration = CONSTRUCT_SOURCE_DURATIONS.get(full_key)
        if duration is None:
            return
        constructs[full_key] = ctx.frame + duration
        if ctx.state is not None:
            ctx.state.geo_construct_present = True
        if ctx.member.character.ascension >= 4:
            ctx.run_effects(ActionEffects(applied_effects=[a4_effect(ctx.index)]), A4_NAME)
            record_rule('a4', True, f'{A4_NAME}：检测到岩元素创造物', construct_source=full_key)

    def followup_delay(ctx, followup, ordinal):
        source = followup.skill.source
        if source is None or source.character_id != ctx.owner:
            return None
        if source.key == 'a1_tapestry':
            return A1_TAPESTRY_DELAY
        if source.key == 'kinu':
            return KINU_FIRST_TICK + KINU_ATTACK_DELAY
        return None

    def expire_state(ctx, key, target):
        if ctx.state is None:
            return False
        if not any(key == f'chiori.{k}' for k in EXPIRY_KEYS):
            return False
        return expire_in_place(ctx.state, key)

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        resolve_action=resolve_action,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        observe_hit=observe_hit,
        followup_delay=followup_delay,
        expire_state=expire_state,
    )
