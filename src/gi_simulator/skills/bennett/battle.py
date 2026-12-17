"""班尼特的时间相关特例：战技冷却（突破一、突破四）、二段蓄力不击飞、产球、领域判定次数与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import load_battle_timings
from .definition import A1_COOLDOWN_REDUCTION, A4_COOLDOWN_REDUCTION, FIELD_TICKS
from .mechanics import HOLD_PARAMS, expire_in_place, in_field_buff, parse_hold_c4, record_rule

# gcsim：点按命中产生 2 或 3 个（25%）火元素微粒（0.3 秒判定一次）；各段蓄力（含二段与四命追击）命中产生 3 个（1.5 秒一次）。
PRESS_PARTICLE_THIRD = 0.25
PRESS_PARTICLE_GATE_FRAMES = 18
HOLD_PARTICLES = 3
HOLD_PARTICLE_GATE_FRAMES = 90
# gcsim：班尼特的微粒拾取延迟为 80 帧（其他角色默认 100 帧）。
PARTICLE_DELAY_FRAMES = 80
# gcsim：鼓舞领域每次判定使当前场上角色附着火元素（自身附着 126 帧），万叶、砂糖等的元素转化可以吸收。
FIELD_SELF_AURA_FRAMES = 126


SKILL_ACTIONS = ('skill', 'skill_hold', 'skill_hold_2')
CUSTOM_SKILL_ACTIONS = SKILL_ACTIONS[2:]
# 四命追击：一段蓄力带 hold_c4=1 时的命中帧、动作时长与衔接帧（gcsim hold=1,c4）。
C4_TIMING = 'bennett.skill_hold_c4'
# 突破四：二段蓄力不击飞班尼特时的动作时长与衔接帧（gcsim hold=2,a4），命中帧不变。
NO_LAUNCH_TIMING = 'bennett.skill_hold_2_a4'


def use_variant(timing, origins, variant_key):
    """改用同一动作另一种打法的命中帧、时长与衔接帧；用户覆盖的字段保留。"""
    variant = load_battle_timings().actions[variant_key]
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = list(variant.hit_frames)
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = variant.duration_frames
    custom = {k: v for k, v in timing.transition_frames.items() if origins.get(f'transition_frames.{k}') != 'builtin'}
    timing.transition_frames = {**variant.transition_frames, **custom}


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'skill_hold' and parse_hold_c4(ctx.action_params):
        use_variant(timing, origins, C4_TIMING)
    if key not in SKILL_ACTIONS or not timing.cooldown_frames:
        return
    ascension = ctx.member.character.ascension
    cooldown = timing.cooldown_frames
    if ascension >= 1:
        cooldown = int(cooldown * (100 - A1_COOLDOWN_REDUCTION) / 100)
    if ascension >= 4 and in_field_buff(ctx.world):
        cooldown = int(cooldown * (100 - A4_COOLDOWN_REDUCTION) / 100)
        record_rule('a4', True, '受鼓舞领域加成时热情过载冷却减半', cooldown=cooldown)
        if key == 'skill_hold_2':
            use_variant(timing, origins, NO_LAUNCH_TIMING)
            record_rule('a4', True, '受鼓舞领域加成时二段蓄力不会击飞班尼特')
    timing.cooldown_frames = float(cooldown)


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'bennett.field' and period.count is None:
        period.count = FIELD_TICKS


def expire_period(ctx, key):
    if key == 'bennett.field':
        expire_in_place(ctx.world, 'field')


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') == 'field_tick':
        ctx.apply_self_aura('pyro', FIELD_SELF_AURA_FRAMES)


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'skill_press' and ctx.ready('press_particles'):
        ctx.gate('press_particles', PRESS_PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(3 if ctx.random() < PRESS_PARTICLE_THIRD else 2, 'pyro', PARTICLE_DELAY_FRAMES)
    elif source.key.startswith('skill_hold') and ctx.ready('hold_particles'):
        ctx.gate('hold_particles', HOLD_PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(HOLD_PARTICLES, 'pyro', PARTICLE_DELAY_FRAMES)


def battle_adapter():
    return BattleAdapter(normal_count=5, action_params={'skill_hold': HOLD_PARAMS}, adjust_timing=adjust_timing, configure_period=configure_period,
                         expire_period=expire_period, resolved=resolved, sample_cast=sample_cast,
                         cooldown_keys={key: 'skill' for key in CUSTOM_SKILL_ACTIONS},
                         talent_categories={key: 'skill' for key in CUSTOM_SKILL_ACTIONS})
