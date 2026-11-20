"""班尼特的时间相关特例：战技冷却（突破一、突破四）、产球、领域判定次数与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import A1_COOLDOWN_REDUCTION, A4_COOLDOWN_REDUCTION, FIELD_TICKS
from .mechanics import expire_in_place, in_field_buff, record_rule

# gcsim：点按命中产生 2 或 3 个（25%）火元素微粒（0.3 秒判定一次）；蓄力命中产生 3 个（1.5 秒一次）。
PRESS_PARTICLE_THIRD = 0.25
PRESS_PARTICLE_GATE_FRAMES = 18
HOLD_PARTICLES = 3
HOLD_PARTICLE_GATE_FRAMES = 90
# gcsim：班尼特的微粒拾取延迟为 80 帧（其他角色默认 100 帧）。
PARTICLE_DELAY_FRAMES = 80


def adjust_timing(ctx, key, previous, timing, origins):
    if key not in ('skill', 'skill_hold') or not timing.cooldown_frames:
        return
    ascension = ctx.member.character.ascension
    cooldown = timing.cooldown_frames
    if ascension >= 1:
        cooldown = int(cooldown * (100 - A1_COOLDOWN_REDUCTION) / 100)
    if ascension >= 4 and in_field_buff(ctx.world):
        cooldown = int(cooldown * (100 - A4_COOLDOWN_REDUCTION) / 100)
        record_rule('a4', True, '受鼓舞领域加成时热情过载冷却减半', cooldown=cooldown)
    timing.cooldown_frames = float(cooldown)


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'bennett.field' and period.count is None:
        period.count = FIELD_TICKS


def expire_period(ctx, key):
    if key == 'bennett.field':
        expire_in_place(ctx.world, 'field')


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'skill_press' and ctx.ready('press_particles'):
        ctx.gate('press_particles', PRESS_PARTICLE_GATE_FRAMES)
        ctx.particles(3 if ctx.random() < PRESS_PARTICLE_THIRD else 2, 'pyro', PARTICLE_DELAY_FRAMES)
    elif source.key.startswith('skill_hold') and ctx.ready('hold_particles'):
        ctx.gate('hold_particles', HOLD_PARTICLE_GATE_FRAMES)
        ctx.particles(HOLD_PARTICLES, 'pyro', PARTICLE_DELAY_FRAMES)


def battle_adapter():
    return BattleAdapter(normal_count=5, adjust_timing=adjust_timing, configure_period=configure_period,
                         expire_period=expire_period, resolved=resolved)
