"""云堇的时间相关特例：战技三档蓄力帧表与产球、一命冷却缩减、六命攻速与飞云旗阵到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import (
    C1_CD_REDUCTION,
    C6_ATTACK_SPEED,
    CHARACTER_ID,
    SKILL_CD_START_FRAMES,
    SKILL_HIT_FRAMES,
    SKILL_PARAMS,
    SKILL_PARTICLE_ICD_FRAMES,
)
from .mechanics import EXPIRY_KEYS, expire_in_place, parse_skill_params, record_rule

ACTION_PARAMS = {
    'skill': SKILL_PARAMS,
    'skill_hold': SKILL_PARAMS,
}

SKILL_TIMINGS_BY_ANIM = (
    {
        'duration_frames': 62.0,
        'transition_frames': {
            'normal': 62.0,
            'charged': 62.0,
            'skill': 62.0,
            'burst': 62.0,
            'dash': 49.0,
            'jump': 48.0,
            'swap': 59.0,
        },
        'hit_frames': [float(SKILL_HIT_FRAMES[0])],
        'cooldown_start_frame': float(SKILL_CD_START_FRAMES[0]),
    },
    {
        'duration_frames': 97.0,
        'transition_frames': {
            'normal': 96.0,
            'charged': 97.0,
            'skill': 97.0,
            'burst': 97.0,
            'dash': 85.0,
            'jump': 85.0,
            'swap': 95.0,
        },
        'hit_frames': [float(SKILL_HIT_FRAMES[1])],
        'cooldown_start_frame': float(SKILL_CD_START_FRAMES[1]),
    },
    {
        'duration_frames': 141.0,
        'transition_frames': {
            'normal': 140.0,
            'charged': 141.0,
            'skill': 141.0,
            'burst': 141.0,
            'dash': 129.0,
            'jump': 129.0,
            'swap': 138.0,
        },
        'hit_frames': [float(SKILL_HIT_FRAMES[2])],
        'cooldown_start_frame': float(SKILL_CD_START_FRAMES[2]),
    },
)


def _cons(ctx) -> int:
    return constellation_level(ctx.member.character, ctx.member.constellation)


def party_cooldown_reduction(ctx, actor, cooldown_key):
    if actor == CHARACTER_ID and cooldown_key == 'skill' and _cons(ctx) >= 1:
        record_rule('c1', True, '一命飞身趟马：旋云开相冷却时间缩短 18%')
        return C1_CD_REDUCTION
    return 0.0


def party_attack_speed(ctx, actor):
    if _cons(ctx) < 6:
        return 0.0
    state = ctx.state
    if state is None or not state.flag_active:
        return 0.0
    if state.flag_stacks.get(actor, 0) <= 0:
        return 0.0
    return C6_ATTACK_SPEED


def battle_adapter() -> BattleAdapter:
    def initialize(ctx, supplied):
        if ctx.state is not None:
            ctx.state.battle_managed = True

    def prepare_inputs(ctx, action):
        if getattr(action, 'key', '') == 'burst' and ctx.state is not None:
            # gcsim burst.go：施放元素爆发第 0 帧清除旧的飞云旗阵状态
            ctx.state.flag_active = False
            ctx.state.flag_stacks = {}
        return None

    def adjust_timing(ctx, key, previous, timing, origins):
        if key not in ('skill', 'skill_hold'):
            return
        params = dict(ctx.action_params or {})
        default_hold = 2 if key == 'skill_hold' else 0
        anim_idx, charge_level = parse_skill_params(params, default_hold=default_hold)
        spec = SKILL_TIMINGS_BY_ANIM[anim_idx]
        timing.duration_frames = spec['duration_frames']
        timing.transition_frames = dict(spec['transition_frames'])
        timing.hit_frames = list(spec['hit_frames'])
        timing.cooldown_start_frame = spec['cooldown_start_frame']
        timing.aura_units = 4.0 if charge_level == 2 else 2.0

    def resolved(ctx, execution, skill):
        source = getattr(skill, 'source', None)
        if source is None or source.character_id != CHARACTER_ID:
            return
        if source.key not in ('skill_press', 'skill_charge_1', 'skill_charge_2'):
            return
        if not ctx.ready('yunjin.particle_icd'):
            return
        ctx.gate('yunjin.particle_icd', SKILL_PARTICLE_ICD_FRAMES, inclusive=True)
        if source.key == 'skill_press':
            count = 2
        elif source.key == 'skill_charge_1':
            count = 2 if ctx.random() < 0.5 else 3
        else:
            count = 3
        ctx.particles(count, 'geo')

    def expire_state(ctx, key, target):
        name = key.removeprefix('yunjin.')
        if not key.startswith('yunjin.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(
        normal_count=5,
        action_params=ACTION_PARAMS,
        initialize=initialize,
        prepare_inputs=prepare_inputs,
        adjust_timing=adjust_timing,
        resolved=resolved,
        party_cooldown_reduction=party_cooldown_reduction,
        party_attack_speed=party_attack_speed,
        expire_state=expire_state,
    )
