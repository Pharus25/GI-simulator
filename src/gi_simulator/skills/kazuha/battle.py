"""枫原万叶的时间相关特例：元素转化检查、乱岚拨止映射与帧数、滑翔取消、一命冷却、领域跳数、状态到期。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.data.reaction_rules import GAUGE_RULES
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from .definition import (ABSORB_ELEMENTS, C1_COOLDOWN_REDUCTION, FIELD_TICKS, SKILL_ABSORB_INTERVAL,
                         BURST_ABSORB_START, BURST_ABSORB_INTERVAL, BURST_ABSORB_CHECKS, GLIDE_CANCEL_TIMINGS,
                         SKILL_PARAMS)
from .mechanics import EXPIRY_KEYS, absorb_in_place, expire_in_place, glide_cancel, record_rule

# gcsim：长按千早振后的乱岚拨止在 41 帧命中，其余衔接帧见下；点按版本使用 battle_timings.json。
MIDARE_HOLD_HIT = 41
MIDARE_HOLD_DURATION = 61
MIDARE_HOLD_TRANSITIONS = {'skill': 60, 'burst': 60, 'dash': 48, 'jump': 55, 'swap': 54}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def resolve_action(state, key):
    """千早振后的高空下落攻击即乱岚拨止。"""
    if state is not None and key == 'high_plunge' and state.midare_ready:
        return 'midare_ranzan'
    return key


def adjust_timing(ctx, key, previous, timing, origins):
    state = ctx.state
    if key in ('skill', 'skill_hold') and _cons(ctx) >= 1 and timing.cooldown_frames:
        timing.cooldown_frames = timing.cooldown_frames * (100 - C1_COOLDOWN_REDUCTION) / 100
    if key in GLIDE_CANCEL_TIMINGS and glide_cancel(ctx.action_params):
        duration, transitions = GLIDE_CANCEL_TIMINGS[key]
        if origins.get('duration_frames') == 'builtin':
            timing.duration_frames = float(duration)
        kept = {k: v for k, v in timing.transition_frames.items() if origins.get(f'transition_frames.{k}') != 'builtin'}
        timing.transition_frames = {**{k: float(v) for k, v in transitions.items()}, **kept}
    if key == 'midare_ranzan' and state is not None:
        if state.midare_hold:
            timing.hit_frames = [MIDARE_HOLD_HIT]
            timing.duration_frames = MIDARE_HOLD_DURATION
            timing.transition_frames = {k: float(v) for k, v in MIDARE_HOLD_TRANSITIONS.items()}
        if state.skill_absorb is not None and ctx.member.character.ascension >= 1:
            # 相闻之剑法比乱岚拨止早一帧命中，单独附着。
            hit = timing.hit_frames[0]
            timing.hit_frames = [hit - 1, hit]
            shifted = {i + 1: config for i, config in timing.hit_applications.items()}
            timing.hit_applications = {0: AttachmentConfig(icd_frames=0, icd_group='kazuha.soumon'), **shifted}
    if key == 'field_tick' and state is not None and state.field_absorb is not None:
        timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]


def check_absorb(ctx, which):
    # 千早振与万叶之一刀的转化判定范围以角色为中心，也会吸收角色自身的元素（如鼓舞领域的火元素，gcsim 同）。
    present = ctx.absorbable_elements_around_player
    element = next((e for e in ABSORB_ELEMENTS if e in present), None)
    return element is not None and absorb_in_place(ctx.state, which, element)


def schedule_checks(ctx, which, first, interval, count):
    def check(n):
        if check_absorb(ctx, which) or n + 1 >= count:
            return
        ctx.schedule(ctx.frame + interval, lambda: check(n + 1))
    ctx.schedule(first, lambda: check(0))


def order_field_tick(ctx):
    """同一次判定的附加元素伤害与风元素持续伤害同帧命中。gcsim 先排入附加元素的攻击，但同帧内反应立即结算、
    未反应的附着延到帧末：附加元素能与敌人身上的元素反应时它先结算（如火元素蒸发水元素后风元素无物可扩散），
    否则风元素先扩散、附加元素在帧末才附着（空附着时风元素不会扩散刚附加的元素）。"""
    state = ctx.state
    present = [e for e, v in ctx.aura_elements.items() if v.get('units', 0) > 0]
    state.field_absorb_first = any(GAUGE_RULES.get((state.field_absorb, e)) for e in present)


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    if key == 'field_tick' and ctx.state is not None and ctx.state.field_absorb is not None:
        order_field_tick(ctx)
    if key in ('skill', 'skill_hold') and ctx.member.character.ascension >= 1:
        hit = execution.timing.hit_frames[0]
        schedule_checks(ctx, 'skill', execution.start + 1, SKILL_ABSORB_INTERVAL,
                        max(1, math.floor(hit / SKILL_ABSORB_INTERVAL)))
    if key == 'burst':
        schedule_checks(ctx, 'burst', execution.start + BURST_ABSORB_START, BURST_ABSORB_INTERVAL, BURST_ABSORB_CHECKS)
        if _cons(ctx) >= 1:
            ctx.reset_cooldown('skill')
            record_rule('c1_cooldown', True, '施放万叶之一刀，重置千早振冷却')


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'kazuha.field' and period.count is None:
        period.count = FIELD_TICKS


def expire_state(ctx, key, target):
    name = key.removeprefix('kazuha.')
    if not key.startswith('kazuha.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, resolve_action=resolve_action, adjust_timing=adjust_timing,
                         sample_cast=sample_cast, configure_period=configure_period, expire_state=expire_state,
                         talent_categories={'midare_ranzan': 'normal'},
                         action_params={'skill': SKILL_PARAMS, 'skill_hold': SKILL_PARAMS})
