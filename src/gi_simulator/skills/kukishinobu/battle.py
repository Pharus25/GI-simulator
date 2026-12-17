"""久岐忍的时间相关特例：草轮节奏与产球、爆发段数、到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import RING_START, RING_INTERVAL, BURST_START, BURST_INTERVAL, PARTICLE_GATE_FRAMES, PARTICLE_CHANCE
from .mechanics import EXPIRY_KEYS, burst_hits, expire_in_place


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'kukishinobu.ring':
        period.first, period.interval = RING_START + RING_INTERVAL, RING_INTERVAL


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'burst' and origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [float(BURST_START + BURST_INTERVAL * i) for i in range(burst_hits(ctx.world))]


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'ring' or not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
    if ctx.random() < PARTICLE_CHANCE:
        ctx.particles(1, 'electro')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return 0 if key == 'c4_thunder' else None


def expire_period(ctx, key):
    if key == 'kukishinobu.ring':
        expire_in_place(ctx.world, 'ring')


def expire_state(ctx, key, target):
    name = key.removeprefix('kukishinobu.')
    if not key.startswith('kukishinobu.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, configure_period=configure_period, adjust_timing=adjust_timing,
                         resolved=resolved, followup_delay=followup_delay, expire_period=expire_period,
                         expire_state=expire_state)
