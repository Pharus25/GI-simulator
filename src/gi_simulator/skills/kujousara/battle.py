"""九条裟罗的时间相关特例：蓄力缩短、天狗咒雷延迟与快照、产球、A4 回能与 C1 减冷却。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from gi_simulator.models.battle import AttachmentConfig
from .definition import (
    A4_ICD_FRAMES,
    AIMED_A1_DURATION,
    AIMED_A1_HITMARK,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    AIM_PARAMS,
    AMBUSH_DELAY_FRAMES,
    BURST_CLUSTER_HITMARKS,
    BURST_CLUSTER_ICD_FRAMES,
    BURST_CLUSTER_ICD_GROUP,
    BURST_CLUSTER_ICD_HITS,
    BURST_TITANBREAKER_HITMARK,
    C1_CD_REDUCTION_FRAMES,
    C1_ICD_FRAMES,
    C1_NAME,
    C2_HITMARK,
    C2_SNAPSHOT_FRAME,
    DEFAULT_TRAVEL,
    DEFINITION,
    NORMAL_PARAMS,
    SKILL_PARTICLE_COUNT,
    SKILL_PARTICLE_ICD_FRAMES,
)
from .mechanics import (
    BASIC_ATTACKS,
    COVER_STATE_KEY,
    a4_effects,
    atk_buff_effects,
    burst_cluster_strands,
    cons_of,
    owner,
    parse_aim_params,
    parse_travel,
    record_rule,
)

NORMALS = frozenset(k for k in BASIC_ATTACKS if k.startswith('normal_attack_'))
ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'ambush': 'skill',
    'ambush_c2': 'skill',
}


def _try_trigger_c1(ctx) -> None:
    if cons_of(ctx.member) >= 1 and ctx.ready('c1'):
        ctx.gate('c1', C1_ICD_FRAMES, inclusive=True)
        ctx.reduce_cooldown('skill', C1_CD_REDUCTION_FRAMES)
        record_rule('c1', True, f'{C1_NAME}：战技冷却时间减少 1 秒')


def _apply_atk_buff_and_c1(ctx) -> None:
    if not ctx.ready('atk_buff_tick'):
        return
    ctx.gate('atk_buff_tick', 1, inclusive=False)
    ctx.run_effects(atk_buff_effects(ctx.world), 'kujousara.atk_buff')
    _try_trigger_c1(ctx)


def _schedule_ambush(ctx, ambush_key: str, snapshot_delay: int, hit_delay: int) -> None:
    skill_level = ctx.state.skill_level if ctx.state is not None else DEFINITION.action_level(ctx.world, 'combat2')
    snap_holder: list = []

    def _freeze() -> None:
        idx, _ = owner(ctx.world)
        if idx is not None:
            snap_holder.append(capture_stat_snapshot(ctx.world, idx))
            ctx.log('stat_snapshot', action=ambush_key, buffs=[e.buff.name for e in snap_holder[0].buffs])

    def _spawn() -> None:
        snap = snap_holder[0] if snap_holder else None
        ctx.start_action(DEFINITION.action(ambush_key, level=skill_level, level_mode='final'), snapshot=snap)

    ctx.schedule(ctx.frame + snapshot_delay, _freeze)
    ctx.schedule(ctx.frame + hit_delay, _spawn)


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied) -> None:
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins) -> None:
        params = ctx.action_params
        if key in NORMALS or key == 'aimed_shot':
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'charged_attack':
            hold, travel = parse_aim_params(params)
            if hold == 0:
                release = AIMED_HITMARKS[0]
                duration = AIMED_DURATIONS[0]
                aura_units = 0.0
            else:
                has_a1 = (
                    ctx.member.character.ascension >= 1
                    and ctx.state is not None
                    and ctx.state.cover_active
                )
                release = AIMED_A1_HITMARK if has_a1 else AIMED_HITMARKS[1]
                duration = AIMED_A1_DURATION if has_a1 else AIMED_DURATIONS[1]
                aura_units = 1.0

            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}
            if origins.get('snapshot_frame') == 'builtin':
                timing.snapshot_frame = float(release)
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(release + travel)]
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=aura_units, icd_frames=0.0),
                }
            return

        if key == 'burst':
            strands = burst_cluster_strands(cons_of(ctx.member))
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [
                    float(BURST_TITANBREAKER_HITMARK),
                    *(float(f) for f in BURST_CLUSTER_HITMARKS for _ in range(strands)),
                ]
                cluster_attach = AttachmentConfig(
                    aura_units=1.0,
                    icd_group=BURST_CLUSTER_ICD_GROUP,
                    icd_frames=BURST_CLUSTER_ICD_FRAMES,
                    icd_hits=BURST_CLUSTER_ICD_HITS,
                )
                timing.hit_applications = {
                    0: AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                    **{i: cluster_attach for i in range(1, len(timing.hit_frames))},
                }

    def sample_cast(ctx, execution) -> None:
        act_key = getattr(execution.action, 'key', '')
        if act_key == 'skill':
            if ctx.state is not None:
                ctx.state.cover_active = True
                ctx.state.skill_level = DEFINITION.action_level(ctx.world, 'combat2')
            if cons_of(ctx.member) >= 2:
                _schedule_ambush(ctx, 'ambush_c2', C2_SNAPSHOT_FRAME, C2_HITMARK)
            return

        if act_key == 'charged_attack':
            hold, travel = parse_aim_params(getattr(execution.action, 'params', None))
            if hold == 1 and ctx.state is not None and ctx.state.cover_active:
                has_a1 = ctx.member.character.ascension >= 1
                release = AIMED_A1_HITMARK if has_a1 else AIMED_HITMARKS[1]
                ctx.state.cover_active = False
                ctx.invalidate_state(COVER_STATE_KEY)
                _schedule_ambush(ctx, 'ambush', release, release + travel + AMBUSH_DELAY_FRAMES)

    def expire_state(ctx, key) -> bool:
        if key == COVER_STATE_KEY:
            if ctx.state is not None:
                ctx.state.cover_active = False
            return True
        return False

    def resolved(ctx, execution, skill) -> None:
        source = skill.source
        if source is None or source.character_id != ctx.owner:
            return
        if source.key in ('tengu_juurai_ambush', 'tengu_juurai_ambush_c2'):
            if source.key == 'tengu_juurai_ambush' and ctx.ready('particles'):
                ctx.gate('particles', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
                ctx.particles(SKILL_PARTICLE_COUNT, 'electro')
            if ctx.member.character.ascension >= 4 and ctx.ready('a4'):
                ctx.gate('a4', A4_ICD_FRAMES, inclusive=True)
                ctx.run_effects(a4_effects(ctx.world), 'kujousara.a4')
            ctx.schedule(ctx.frame + 1, lambda: _apply_atk_buff_and_c1(ctx))
            return

        if source.key in ('tengu_juurai_titanbreaker', 'tengu_juurai_stormcluster'):
            _try_trigger_c1(ctx)
            ctx.schedule(ctx.frame + 1, lambda: _apply_atk_buff_and_c1(ctx))

    return BattleAdapter(
        normal_count=5,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        expire_state=expire_state,
        resolved=resolved,
    )
