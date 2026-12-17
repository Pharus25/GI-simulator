"""薇斯纳的时间相关特例：翔风剑境界与风翎的命中帧、辉映同步、退场清除整肃与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.skills.stellar import current_radiance
from .definition import PINIONS, PINION_DELAY_FRAMES, BLADE_3_HITS, PARTICLES, PARTICLE_GATE_FRAMES, PARTICLE_KEYS
from .mechanics import BASIC_ATTACKS, expires, expire_in_place, leave_field, resolve_key

# 风翎、各阶翔风剑与六命变移（本体与灵剑）共用一个附着冷却：2 秒内只附着一次（ellen.wiki）。
FEATHER_ICD = AttachmentConfig(icd_group='vesna.feather', icd_frames=120, icd_sequence=[1.0])
PINION_SPACING = 4  # 未查到，使用默认值：同一段的两枚风翎间隔 4 帧
WINDBORNE_HITS = {1: 1, 2: 2, 3: BLADE_3_HITS + 1}


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def resolve_action(state, key):
    return resolve_key(state, key)


def _append_pinions(timing, count):
    last = max(timing.hit_frames)
    start = len(timing.hit_frames)
    timing.hit_frames = [*timing.hit_frames,
                         *(float(last + PINION_DELAY_FRAMES + i * PINION_SPACING) for i in range(count))]
    timing.hit_applications = {**timing.hit_applications, **{start + i: FEATHER_ICD for i in range(count)}}
    timing.persist_hits = True  # 风翎为协同攻击，取消后续动作不影响其命中


def adjust_timing(ctx, key, previous, timing, origins):
    state = ctx.state
    if state is None:
        return
    sync_radiance(ctx)
    active = state.mode and not state.ending  # 最后一次最高境界翔风剑之后的动作在结算前退出巡风列装
    if key == 'windborne':
        # 内置时间轴为三阶（四段灵剑与最终段）；一阶、二阶取其前段。
        timing.hit_frames = timing.hit_frames[:WINDBORNE_HITS[state.level]]
        timing.hit_applications = {i: FEATHER_ICD for i in range(len(timing.hit_frames))}
    elif key == 'transpose':
        timing.hit_applications = {0: FEATHER_ICD, 1: FEATHER_ICD}
        if active:
            _append_pinions(timing, 1)
    elif key in BASIC_ATTACKS and active and PINIONS[key]:
        _append_pinions(timing, PINIONS[key])


def prepare_inputs(ctx, execution):
    sync_radiance(ctx)


def resolved(ctx, execution, skill):
    """战技、风翎、翔风剑、灵剑、爆发与变移每次命中产 1 个微粒，共用 2.5 秒冷却。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key not in PARTICLE_KEYS:
        return
    if ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=False)
        ctx.particles(PARTICLES, 'anemo')


def before_switch(ctx):
    leave_field(ctx.world)


def expire_state(ctx, key, target):
    name = key.removeprefix('vesna.')
    if not key.startswith('vesna.') or not expires(name):
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=6, resolve_action=resolve_action, adjust_timing=adjust_timing,
                         prepare_inputs=prepare_inputs, resolved=resolved, before_switch=before_switch, expire_state=expire_state,
                         talent_categories={'windborne': 'skill', 'transpose': 'skill'})
