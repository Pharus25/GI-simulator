"""柯莱的时间相关特例：瞄准蓄力与飞行延迟、飞叶轮返回与新叶、领域跃动与延长、产球与六命。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.events import ReactionEvent
from .definition import (
    A1_NAME,
    A4_EXTEND_FRAMES,
    A4_MARK_DURATION_FRAMES,
    A4_MARK_INTERVAL,
    A4_MAX_EXTENSIONS,
    A4_NAME,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    AIM_PARAMS,
    BURST_EXPLOSION_FRAME,
    BURST_LEAP_FIRST_FRAME,
    BURST_LEAP_INTERVAL,
    BURST_ZONE_DURATION_FRAMES,
    C2_NAME,
    C2_SPROUT_EXTEND_FRAMES,
    C6_NAME,
    CHARACTER_ID,
    DEFAULT_TRAVEL,
    DEFINITION,
    NORMAL_PARAMS,
    SKILL_PARTICLE_COUNT,
    SKILL_RELEASE_FRAME,
    SKILL_RETURN_FRAME,
    SPROUT_DURATION_FRAMES,
    SPROUT_FIRST_DELAY,
    SPROUT_TICK_INTERVAL,
)
from .mechanics import (
    DENDRO_REACTIONS,
    NORMALS,
    ascension_of,
    cons_of,
    parse_aim_params,
    parse_travel,
    record_rule,
)
from .models import ColleiState

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'sprout': 'skill',
    'c6_mini_cuilein': 'skill',
    'leap': 'burst',
}


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def _owner_index(ctx) -> int | None:
    for i, m in enumerate(ctx.world.party):
        if m.character.id == CHARACTER_ID:
            return i
    return None


def battle_adapter() -> BattleAdapter:
    skill_version = 0
    sprout_version = 0
    burst_version = 0

    skill_c2_pending = False
    skill_window_active = False
    sprout_should_proc = False
    sprout_should_extend = False
    sprout_extended = False
    sprout_active = False
    sprout_end_frame = -1

    burst_active = False
    burst_end_frame = -1
    burst_extend_count = 0
    # 角色 ID -> 突破四标记到期帧（含该帧仍有效）
    a4_mark_until: dict[int, int] = {}

    # 每次战技施放的逐次标记：[execution, particle_done, c6_done]，用身份比对避免 id 复用。
    skill_executions: dict[int, list] = {}

    def _sync_state(ctx) -> None:
        state = ctx.state
        if state is None:
            return
        state.skill_window_active = skill_window_active
        state.sprout_active = sprout_active
        state.sprout_should_proc = sprout_should_proc
        state.sprout_should_extend = sprout_should_extend
        state.sprout_extended = sprout_extended
        state.burst_active = burst_active
        state.burst_extend_count = burst_extend_count

    def initialize(ctx, supplied) -> None:
        if ctx.state is None:
            ctx.world.character_states[CHARACTER_ID] = ColleiState()
        ctx.state.battle_managed = True
        _sync_state(ctx)

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        params = ctx.action_params
        if key in NORMALS or key == 'aimed_shot':
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'charged_attack':
            hold, travel = parse_aim_params(params)
            release = AIMED_HITMARKS[hold]
            duration = AIMED_DURATIONS[hold]
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {
                'normal': float(duration),
                'charged': float(duration),
                'skill': float(duration),
                'burst': float(duration),
                'dash': float(release),
                'jump': float(release),
                'swap': float(duration),
            }
            if origins.get('snapshot_frame') == 'builtin':
                timing.snapshot_frame = float(release)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(release + travel)]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=0.0)
                    if hold == 0
                    else AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                }

    def _sprout_tick(ctx, token: int, snap) -> None:
        nonlocal sprout_active
        if token != sprout_version or ctx.frame > sprout_end_frame:
            if token == sprout_version:
                sprout_active = False
                _sync_state(ctx)
            return
        ctx.start_action(DEFINITION.action('sprout', level=10, level_mode='final'), snapshot=snap)
        ctx.schedule(ctx.frame + SPROUT_TICK_INTERVAL, lambda: _sprout_tick(ctx, token, snap))

    def _open_skill_window(ctx, token: int) -> None:
        nonlocal skill_window_active
        if token != skill_version:
            return
        skill_window_active = True
        _sync_state(ctx)

    def _on_skill_return(ctx, token: int) -> None:
        nonlocal skill_window_active, skill_c2_pending, sprout_version
        nonlocal sprout_active, sprout_end_frame, sprout_extended
        if token != skill_version:
            return
        skill_window_active = False
        skill_c2_pending = False

        if ascension_of(ctx.member) >= 1 and sprout_should_proc:
            sprout_version += 1
            s_token = sprout_version
            duration = SPROUT_DURATION_FRAMES
            if sprout_should_extend:
                duration += C2_SPROUT_EXTEND_FRAMES
                sprout_extended = True
            sprout_active = True
            sprout_end_frame = ctx.frame + duration
            idx = _owner_index(ctx)
            snap = capture_stat_snapshot(ctx.world, idx) if idx is not None else None
            if snap is not None:
                ctx.log('stat_snapshot', action='sprout', buffs=[e.buff.name for e in snap.buffs])
            ctx.schedule(ctx.frame + SPROUT_FIRST_DELAY, lambda: _sprout_tick(ctx, s_token, snap))
            record_rule('a1', True, f'{A1_NAME}：飞叶轮返回，赋予新叶状态', duration_frames=duration)
        _sync_state(ctx)

    def _leap_tick(ctx, token: int, burst_level: int, snap) -> None:
        nonlocal burst_active
        if token != burst_version or ctx.frame > burst_end_frame:
            if token == burst_version:
                burst_active = False
                _sync_state(ctx)
            return
        ctx.start_action(DEFINITION.action('leap', level=burst_level, level_mode='final'), snapshot=snap)
        ctx.schedule(ctx.frame + BURST_LEAP_INTERVAL, lambda: _leap_tick(ctx, token, burst_level, snap))

    def _a4_mark_tick(ctx, token: int) -> None:
        if token != burst_version or ctx.frame > burst_end_frame:
            return
        active_idx = ctx.world.active_index
        if 0 <= active_idx < len(ctx.world.party):
            active_id = ctx.world.party[active_idx].character.id
            a4_mark_until[active_id] = ctx.frame + A4_MARK_DURATION_FRAMES
        ctx.schedule(ctx.frame + A4_MARK_INTERVAL, lambda: _a4_mark_tick(ctx, token))

    def _on_burst_explosion(ctx, token: int, burst_level: int) -> None:
        nonlocal burst_active, burst_end_frame, burst_extend_count
        if token != burst_version:
            return
        burst_active = True
        burst_end_frame = ctx.frame + BURST_ZONE_DURATION_FRAMES
        # 本地描述「一次猫猫秘宝中至多延长 3 次」，每次施放清零；gcsim 的 burstExtendCount 从不清零属其疏漏。
        burst_extend_count = 0
        idx = _owner_index(ctx)
        snap = capture_stat_snapshot(ctx.world, idx) if idx is not None else None
        if snap is not None:
            ctx.log('stat_snapshot', action='leap', buffs=[e.buff.name for e in snap.buffs])
        ctx.schedule(
            ctx.frame + (BURST_LEAP_FIRST_FRAME - BURST_EXPLOSION_FRAME),
            lambda: _leap_tick(ctx, token, burst_level, snap),
        )
        _a4_mark_tick(ctx, token)
        _sync_state(ctx)

    def sample_cast(ctx, execution) -> None:
        nonlocal skill_version, burst_version
        nonlocal skill_c2_pending, skill_window_active, sprout_should_proc, sprout_should_extend, sprout_extended
        key = _action_key(execution)
        cons = cons_of(ctx.member)
        asc = ascension_of(ctx.member)

        if key == 'skill':
            skill_version += 1
            token = skill_version
            skill_window_active = False
            sprout_should_extend = False
            sprout_extended = False
            sprout_should_proc = cons >= 2 and asc >= 1
            # 本地二命描述「从施放拂花偈叶开始，到此次新叶状态消失前」（gcsim 从第 20 帧起算）
            skill_c2_pending = cons >= 2 and asc >= 1
            skill_executions[id(execution)] = [execution, False, False]
            ctx.schedule(ctx.frame + SKILL_RELEASE_FRAME, lambda: _open_skill_window(ctx, token))
            ctx.schedule(ctx.frame + SKILL_RETURN_FRAME, lambda: _on_skill_return(ctx, token))
            _sync_state(ctx)
            return

        if key == 'burst':
            burst_version += 1
            token = burst_version
            base = ctx.member.talents.burst if ctx.member.talents is not None else 10
            burst_level = DEFINITION.talent_level('combat3', base, cons, 'base')
            ctx.schedule(
                ctx.frame + BURST_EXPLOSION_FRAME,
                lambda: _on_burst_explosion(ctx, token, burst_level),
            )

    def resolved(ctx, execution, skill) -> None:
        if _action_key(execution) != 'skill':
            return
        entry = skill_executions.get(id(execution))
        if entry is None or entry[0] is not execution:
            return
        if not entry[1]:
            entry[1] = True
            ctx.particles(SKILL_PARTICLE_COUNT, 'dendro')
        if cons_of(ctx.member) >= 6 and not entry[2]:
            entry[2] = True
            ctx.start_action(DEFINITION.action('c6_mini_cuilein', level=10, level_mode='final'))
            record_rule('c6', True, f'{C6_NAME}：飞叶轮命中，22 帧后召唤迷你柯里安巴')

    def on_event(ctx, event) -> None:
        nonlocal sprout_should_proc, sprout_should_extend, sprout_extended, sprout_end_frame
        nonlocal burst_extend_count, burst_end_frame
        if not isinstance(event, ReactionEvent) or event.ongoing:
            return
        if event.reaction not in DENDRO_REACTIONS:
            return
        party_ids = {m.character.id for m in ctx.world.party}
        if event.source_id not in party_ids:
            return

        asc = ascension_of(ctx.member)
        cons = cons_of(ctx.member)
        changed = False

        if asc >= 1 and skill_window_active and not sprout_should_proc:
            sprout_should_proc = True
            changed = True
            record_rule('a1', True, f'{A1_NAME}：触发 {event.reaction.value}，返回时将赋予新叶')

        if cons >= 2 and asc >= 1 and not sprout_extended:
            if skill_c2_pending:
                sprout_should_extend = True
                sprout_extended = True
                changed = True
                record_rule('c2', True, f'{C2_NAME}：返回前触发 {event.reaction.value}，新叶持续时间 +3 秒')
            elif sprout_active and ctx.frame <= sprout_end_frame:
                sprout_end_frame += C2_SPROUT_EXTEND_FRAMES
                sprout_extended = True
                changed = True
                record_rule('c2', True, f'{C2_NAME}：新叶期间触发 {event.reaction.value}，持续时间 +3 秒')

        if asc >= 4 and burst_active and ctx.frame <= burst_end_frame and burst_extend_count < A4_MAX_EXTENSIONS:
            if ctx.frame <= a4_mark_until.get(event.source_id, -1):
                burst_end_frame += A4_EXTEND_FRAMES
                burst_extend_count += 1
                changed = True
                record_rule(
                    'a4',
                    True,
                    f'{A4_NAME}：触发 {event.reaction.value}，领域延长 1 秒（{burst_extend_count}/{A4_MAX_EXTENSIONS}）',
                    extend_count=burst_extend_count,
                )

        if changed:
            _sync_state(ctx)

    return BattleAdapter(
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        on_event=on_event,
    )
