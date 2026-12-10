"""甘雨的时间相关特例：二命充能、六命免蓄力、冰棱节奏与单目标命中、冰莲产球、到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import shift_snapshot
from gi_simulator.models.constellations import constellation_level
from .definition import (C2_SKILL_CHARGES, C6_SKIP_FRAMES, BURST_START, SHARD_INTERVAL, SHARD_COUNT, SHARD_MARK_CYCLE,
                         SHARD_RANDOM_HIT)
from .mechanics import EXPIRY_KEYS, expire_in_place


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def charges(ctx, key):
    return C2_SKILL_CHARGES if key == 'skill' and _cons(ctx) >= 2 else 1


def adjust_timing(ctx, key, previous, timing, origins):
    """六命：免蓄力的霜华矢整体提前 83 帧（gcsim）。"""
    if key != 'charged_attack' or ctx.state is None or not ctx.state.c6:
        return
    timing.duration_frames -= C6_SKIP_FRAMES
    timing.hit_frames = [f - C6_SKIP_FRAMES for f in timing.hit_frames]
    shift_snapshot(timing, -C6_SKIP_FRAMES)
    timing.transition_frames = {k: v - C6_SKIP_FRAMES for k, v in timing.transition_frames.items()}


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'ganyu.burst':
        period.first, period.interval, period.count = BURST_START, SHARD_INTERVAL, SHARD_COUNT


def prepare_hit(ctx, execution, hit):
    """单目标：每 5 枚中第 1 枚命中并标记敌人，其余按随机落点的面积比例命中。"""
    if execution.actor != ctx.owner or getattr(execution.action, 'key', '') != 'shard_tick':
        return
    marked = (ctx.state.shards - 1) % SHARD_MARK_CYCLE == 0
    hit.hit = marked or ctx.random() < SHARD_RANDOM_HIT


def resolved(ctx, execution, skill):
    """冰莲出现与绽放的每次命中各产 2 个冰元素微粒（gcsim）。"""
    source = skill.source
    if source is not None and source.character_id == ctx.owner and source.key in ('lotus', 'lotus_bloom'):
        ctx.particles(2, 'cryo')


def expire_state(ctx, key, target):
    name = key.removeprefix('ganyu.')
    if not key.startswith('ganyu.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=6, charges=charges, adjust_timing=adjust_timing,
                         configure_period=configure_period, prepare_hit=prepare_hit, resolved=resolved,
                         expire_state=expire_state,
                         talent_categories={'aimed_shot': 'normal', 'charged_attack_1': 'normal'})
