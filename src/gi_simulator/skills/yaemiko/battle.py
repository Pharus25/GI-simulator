"""八重神子的时间相关特例：三次战技可使用次数、杀生樱落雷节奏与消失、爆发摧毁与突破一重置冷却、重击前摇、产球。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (SKILL_CHARGES, SPAWN_FRAME, FIRST_TICK, TICK_INTERVAL, PARTICLE_GATE_FRAMES, THUNDERBOLT_FIRST,
                         THUNDERBOLT_INTERVAL)
from .mechanics import SAKURA_KEYS, expire_in_place, record_rule, sakura_effect_id

# 从普攻衔接重击省去 14 帧前摇（gcsim 的 NormalAttackState）。
CHARGED_WINDUP = 14
SAKURA_PREFIX = 'yaemiko.sakura_'


def charges(ctx, key):
    return SKILL_CHARGES if key == 'skill' else 1


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'burst' and origins.get('hit_frames') == 'builtin' and ctx.state is not None:
        timing.hit_frames = [*timing.hit_frames, *(THUNDERBOLT_FIRST + THUNDERBOLT_INTERVAL * i
                                                   for i in range(len(ctx.state.sakura)))]
    if key == 'charged_attack' and previous == 'normal' and origins.get('duration_frames') == 'builtin':
        timing.duration_frames -= CHARGED_WINDUP
        timing.hit_frames = [f - CHARGED_WINDUP for f in timing.hit_frames]
        timing.transition_frames = {k: v - CHARGED_WINDUP for k, v in timing.transition_frames.items()}


def sample_cast(ctx, execution):
    """施放天狐显真：摧毁全部杀生樱（停止落雷）；突破一每摧毁一株重置一次战技冷却。"""
    if getattr(execution.action, 'key', '') != 'burst' or ctx.state is None:
        return
    for slot in ctx.state.sakura:
        ctx.cancel_period(sakura_effect_id(slot))
        if ctx.member.character.ascension >= 1:
            ctx.reduce_cooldown('skill', 10 ** 6)
            record_rule('a1', True, '摧毁杀生樱：重置一次战技冷却')


def configure_period(ctx, execution, effect, period):
    if effect.effect_id.startswith(SAKURA_PREFIX):
        period.first, period.interval, period.count = SPAWN_FRAME + FIRST_TICK, TICK_INTERVAL, None


def expire_period(ctx, key):
    if key.startswith(SAKURA_PREFIX):
        expire_in_place(ctx.world, int(key.removeprefix(SAKURA_PREFIX)))


def resolved(ctx, execution, skill):
    """杀生樱落雷每次命中产 1 个雷元素微粒，2.5 秒一次（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key not in SAKURA_KEYS:
        return
    if ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(1, 'electro')


def battle_adapter():
    return BattleAdapter(normal_count=3, charges=charges, adjust_timing=adjust_timing, sample_cast=sample_cast,
                         configure_period=configure_period, expire_period=expire_period, resolved=resolved)
