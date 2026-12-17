"""砂糖的时间相关特例：一命两次可使用次数、重击前摇、大型风灵跳数与元素转化检查、四命冷却缩短与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import (ABSORB_ELEMENTS, ABSORB_START, ABSORB_INTERVAL, BURST_DURATION, C1_CHARGES, C2_EXTENSION,
                         C4_HITS, C4_MIN_REDUCTION, C4_MAX_REDUCTION, C4_COUNT_INTERVAL, CHARGED_WINDUP, field_ticks)
from .mechanics import EXPIRY_KEYS, absorb_in_place, expire_in_place, record_rule


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def charges(ctx, key):
    return C1_CHARGES if key == 'skill' and _cons(ctx) >= 1 else 1


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'charged_attack' and previous in ('normal', 'charged'):
        # gcsim：普攻、重击之后衔接重击时省去 15 帧前摇。
        timing.hit_frames = [f - CHARGED_WINDUP for f in timing.hit_frames]
        timing.duration_frames -= CHARGED_WINDUP
        timing.transition_frames = {k: v - CHARGED_WINDUP for k, v in timing.transition_frames.items()}
    state = ctx.state
    if key == 'field_tick' and state is not None and state.field_absorb is not None:
        timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]


def sample_cast(ctx, execution):
    if getattr(execution.action, 'key', '') != 'burst':
        return
    count = (BURST_DURATION + (C2_EXTENSION if _cons(ctx) >= 2 else 0)) * 60 // ABSORB_INTERVAL

    def check(n):
        present = ctx.absorbable_elements
        element = next((e for e in ABSORB_ELEMENTS if e in present), None)
        if (element is not None and absorb_in_place(ctx.state, element)) or not ctx.state.field_active or n + 1 >= count:
            return
        ctx.schedule(ctx.frame + ABSORB_INTERVAL, lambda: check(n + 1))
    ctx.schedule(execution.start + ABSORB_START, lambda: check(0))


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'sucrose.field' and period.count is None:
        period.count = field_ticks(_cons(ctx))


def resolved(ctx, execution, skill):
    """四命：普攻、重击命中计数（每 0.1 秒至多一次），每 7 次随机缩短元素战技冷却 1～7 秒。"""
    state = ctx.state
    if (state is None or _cons(ctx) < 4 or not execution.command.hit or skill.source is None
            or skill.source.character_id != ctx.owner or skill.damage_type not in ('normal', 'charged')
            or not ctx.ready('c4')):
        return
    ctx.gate('c4', round(C4_COUNT_INTERVAL * 60), inclusive=False)
    if state.c4_hits + 1 < C4_HITS:
        state.c4_hits += 1
        return
    state.c4_hits = 0
    seconds = C4_MIN_REDUCTION + ctx.random() * (C4_MAX_REDUCTION - C4_MIN_REDUCTION)
    ctx.reduce_cooldown('skill', seconds * 60)
    record_rule('c4', True, '普攻与重击累计命中七次，缩短元素战技冷却', seconds=seconds)


def expire_state(ctx, key, target):
    name = key.removeprefix('sucrose.')
    if not key.startswith('sucrose.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, charges=charges, adjust_timing=adjust_timing, sample_cast=sample_cast,
                         configure_period=configure_period, resolved=resolved, expire_state=expire_state)
