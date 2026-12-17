"""提纳里的时间相关特例：花筥箭减蓄力（通塞识 / 六命）、放箭与命中双快照、突破一放箭 +1 帧生效、
战技命中产 3 或 4 颗草微粒与二命领域计时、爆发 travel 平移与次级箭矢命中帧快照。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (
    A1_DURATION,
    A1_DURATION_FRAMES,
    A1_MASTERY,
    A1_NAME,
    AIM_PARAMS,
    AIMED_DURATIONS,
    AIMED_HITMARKS,
    BURST_HITMARKS,
    BURST_PARAMS,
    BURST_RELEASE_FRAME,
    BURST_SECOND_HITMARKS,
    C2_DENDRO_BONUS,
    C2_NAME,
    C2_TOTAL_DURATION,
    C2_TOTAL_FRAMES,
    C6_SKIP_FRAMES,
    CLUSTERBLOOM_COUNT,
    CLUSTERBLOOM_ICD_FRAMES,
    CLUSTERBLOOM_ICD_GROUP,
    CLUSTERBLOOM_ICD_SEQUENCE,
    DEFAULT_BURST_TRAVEL,
    DEFAULT_SKILL_TRAVEL,
    DEFAULT_TRAVEL,
    FIELD_TERM,
    NORMAL_PARAMS,
    SKILL_PARAMS,
    SKILL_PARTICLE_ICD_FRAMES,
    SKILL_PARTICLE_MAX,
    SKILL_PARTICLE_MAX_CHANCE,
    SKILL_PARTICLE_MIN,
    SKILL_RELEASE_FRAME,
    SUFFUSION_SKIP_FRAMES,
    WREATH_TERM,
)
from .mechanics import (
    EXPIRY_KEYS,
    NORMALS,
    effective_aim_hold,
    expire_in_place,
    parse_aim_params,
    parse_travel,
    record_rule,
)

ACTION_PARAMS = {
    **{k: NORMAL_PARAMS for k in NORMALS},
    'aimed_shot': NORMAL_PARAMS,
    'charged_attack_1': NORMAL_PARAMS,
    'charged_attack': AIM_PARAMS,
    'skill': SKILL_PARAMS,
    'burst': BURST_PARAMS,
}
TALENT_CATEGORIES = {
    'aimed_shot': 'normal',
    'charged_attack_1': 'normal',
}


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def _action_key(execution) -> str:
    act = execution.action
    return getattr(act, 'key', '') or (act.source.key if getattr(act, 'source', None) else '')


def _wreath_skip(state, cons: int) -> int:
    skip = SUFFUSION_SKIP_FRAMES if (state is not None and state.vijnanasuffusion) else 0
    if cons >= 6:
        skip += C6_SKIP_FRAMES
    return min(skip, AIMED_HITMARKS[2])


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def adjust_timing(ctx, key, previous, timing, origins):
        params = ctx.action_params
        if key in NORMALS or key in ('aimed_shot', 'charged_attack_1'):
            delta = parse_travel(params) - DEFAULT_TRAVEL
            if delta and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [f + delta for f in timing.hit_frames]
            return

        if key == 'charged_attack':
            hold, travel, wreath = parse_aim_params(params)
            eff_hold = effective_aim_hold(hold, ctx.state)
            cons = _cons(ctx)
            if eff_hold in (0, 1):
                release = AIMED_HITMARKS[eff_hold]
                duration = AIMED_DURATIONS[eff_hold]
                if origins.get('duration_frames') == 'builtin':
                    timing.duration_frames = float(duration)
                timing.transition_frames = {'dash': float(release), 'jump': float(release)}
                if origins.get('snapshot_frame') == 'builtin':
                    timing.snapshot_frame = float(release)
                timing.hit_snapshot_frames = {}
                if origins.get('hit_frames') == 'builtin':
                    timing.hit_frames = [float(release + travel)]
                    timing.hit_applications = {
                        0: AttachmentConfig(aura_units=0.0) if eff_hold == 0
                        else AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                    }
                return

            skip = _wreath_skip(ctx.state, cons)
            release = AIMED_HITMARKS[2] - skip
            duration = AIMED_DURATIONS[2] - skip
            if origins.get('duration_frames') == 'builtin':
                timing.duration_frames = float(duration)
            timing.transition_frames = {'dash': float(release), 'jump': float(release)}
            if origins.get('hit_frames') == 'builtin':
                wreath_hit = float(release + travel)
                cb_hit = float(release + travel + wreath)
                cb_count = CLUSTERBLOOM_COUNT + (1 if cons >= 6 else 0)
                timing.hit_frames = [wreath_hit, *(cb_hit for _ in range(cb_count))]
                timing.snapshot_frame = None
                timing.hit_snapshot_frames = {
                    0: float(release),
                    **{i: wreath_hit for i in range(1, 1 + cb_count)},
                }
                cb_attach = AttachmentConfig(
                    aura_units=1.0,
                    icd_group=CLUSTERBLOOM_ICD_GROUP,
                    icd_frames=CLUSTERBLOOM_ICD_FRAMES,
                    icd_sequence=list(CLUSTERBLOOM_ICD_SEQUENCE),
                )
                apps = {
                    0: AttachmentConfig(aura_units=1.0, icd_frames=0.0),
                    **{i: cb_attach for i in range(1, 1 + CLUSTERBLOOM_COUNT)},
                }
                if cons >= 6:
                    apps[1 + CLUSTERBLOOM_COUNT] = AttachmentConfig(aura_units=1.0, icd_frames=0.0)
                timing.hit_applications = apps
            return

        if key == 'skill':
            travel = parse_travel(params, allowed=SKILL_PARAMS, default=DEFAULT_SKILL_TRAVEL, label='skill')
            if origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [float(SKILL_RELEASE_FRAME + travel)]
            return

        if key == 'burst':
            travel = parse_travel(params, allowed=BURST_PARAMS, default=DEFAULT_BURST_TRAVEL, label='burst')
            if travel and origins.get('hit_frames') == 'builtin':
                timing.hit_frames = [
                    *(float(h + travel) for h in BURST_HITMARKS),
                    *(float(h + travel) for h in BURST_SECOND_HITMARKS),
                ]
                timing.hit_snapshot_frames = {
                    **{i: float(BURST_RELEASE_FRAME) for i in range(len(BURST_HITMARKS))},
                    **{len(BURST_HITMARKS) + i: float(h + travel) for i, h in enumerate(BURST_HITMARKS)},
                }

    def sample_cast(ctx, execution):
        key = _action_key(execution)
        if key == 'charged_attack':
            hold, _, _ = parse_aim_params(execution.action.params)
            if effective_aim_hold(hold, ctx.state) == 2 and ctx.member.character.ascension >= 1:
                release = AIMED_HITMARKS[2] - _wreath_skip(ctx.state, _cons(ctx))

                def grant_a1():
                    if ctx.state is None:
                        return
                    ctx.state.a1 = True
                    ver = ctx.version('a1')
                    record_rule('a1', True, f'{A1_NAME}：发射{WREATH_TERM}，元素精通提升',
                                mastery=A1_MASTERY, duration=A1_DURATION)

                    def clear_a1(v=ver):
                        if ctx.current('a1', v) and ctx.state is not None:
                            ctx.state.a1 = False
                            record_rule('expire', True, f'{A1_NAME}结束')

                    ctx.schedule(ctx.frame + A1_DURATION_FRAMES, clear_a1, priority=0)

                # gcsim aimed.go: c.Core.Tasks.Add(c.a1, aimedWreathHitmark-skip+1)
                ctx.schedule(execution.start + release + 1, grant_a1, priority=0)
        elif key == 'skill' and _cons(ctx) >= 2:
            travel = parse_travel(execution.action.params, allowed=SKILL_PARAMS,
                                  default=DEFAULT_SKILL_TRAVEL, label='skill')

            def grant_c2():
                if ctx.state is None:
                    return
                ctx.state.c2 = True
                ver = ctx.version('c2')
                record_rule('c2', True, f'{C2_NAME}：{FIELD_TERM}内存在敌人，草元素伤害加成提升',
                            bonus=C2_DENDRO_BONUS, duration=C2_TOTAL_DURATION)

                def clear_c2(v=ver):
                    if ctx.current('c2', v) and ctx.state is not None:
                        ctx.state.c2 = False
                        record_rule('expire', True, f'{C2_NAME}结束')

                ctx.schedule(ctx.frame + C2_TOTAL_FRAMES, clear_c2, priority=0)

            # gcsim skill.go: c.QueueCharTask(c.c2, skillRelease+travel)，晚于同帧快照/命中
            ctx.schedule(execution.start + SKILL_RELEASE_FRAME + travel, grant_c2, priority=2)

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is not None and source.character_id == ctx.owner and source.key == 'skill':
            if ctx.ready('particles'):
                ctx.gate('particles', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
                count = SKILL_PARTICLE_MAX if ctx.random() < SKILL_PARTICLE_MAX_CHANCE else SKILL_PARTICLE_MIN
                ctx.particles(count, 'dendro')

    def expire_state(ctx, key, target):
        name = key.removeprefix('tighnari.')
        if not key.startswith('tighnari.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=4,
        action_params=ACTION_PARAMS,
        talent_categories=TALENT_CATEGORIES,
        initialize=initialize,
        adjust_timing=adjust_timing,
        sample_cast=sample_cast,
        resolved=resolved,
        expire_state=expire_state,
    )
