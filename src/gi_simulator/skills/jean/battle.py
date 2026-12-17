"""琴的时间相关特例：风压剑长按帧与产球、爆发出入领域的命中帧、领域判定与到期、突破一抽样、二命攻速、六命到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import StateEvent
from .definition import (A1_CHANCE, C2_ATTACK_SPEED, C2_DURATION, C6_DURATION, FIELD_TICKS,
                         SKILL_PARTICLES, SKILL_PARTICLE_GATE_FRAMES, SKILL_EXTRA_PARTICLE_CHANCE,
                         SKILL_EXTRA_PARTICLE_GATE_FRAMES, SKILL_PARAMS, BURST_PARAMS, SELF_SWIRL_UNITS)
from .mechanics import (ID, NORMAL_ATTACKS, EXPIRY_KEYS, enter_frames, expire_in_place, hold_frames,
                        record_rule)
from .models import JeanHitInputs


def _shift(timing, origins, frames):
    """长按：命中、冷却开始、时长与衔接帧整体推迟（gcsim 在各帧上加长按帧数）。"""
    if origins.get('hit_frames') == 'builtin':
        timing.hit_frames = [f + frames for f in timing.hit_frames]
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames += frames
    if timing.cooldown_start_frame is not None:
        timing.cooldown_start_frame += frames
    for transition, value in list(timing.transition_frames.items()):
        if origins.get(f'transition_frames.{transition}') == 'builtin':
            timing.transition_frames[transition] = value + frames


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'skill':
        hold = hold_frames(ctx.action_params)
        if hold:
            _shift(timing, origins, hold)
    elif key == 'burst' and origins.get('hit_frames') == 'builtin':
        enters = enter_frames(ctx.action_params)
        timing.hit_frames = [*timing.hit_frames, *(float(f) for f in enters[1:])]
    elif key == 'field_tick' and ctx.state is not None and ctx.state.field_ticks == FIELD_TICKS:
        # 最后一次判定（领域消失）同时结算离开领域的伤害。
        timing.hit_frames = [0.0]


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    if key == 'field_tick' and ctx.state is not None and ctx.state.field_ticks >= 1:
        # 持续治疗的每次判定令当前场上角色受到风元素影响（1U），扩散其身上的元素（gcsim ReactWithSelf）。
        swirled = ctx.self_swirl(SELF_SWIRL_UNITS)
        if swirled:
            record_rule('field', True, '领域内的角色受到风元素影响，扩散自身元素', elements=swirled)


def prepare_hit(ctx, execution, hit):
    """突破一：琴的普通攻击每段命中按 50% 抽样是否治疗。"""
    if (execution.actor != ctx.owner or getattr(execution.action, 'key', '') not in NORMAL_ATTACKS
            or ctx.member.character.ascension < 1):
        return
    hit.character_inputs[ctx.owner] = JeanHitInputs(a1_heal=ctx.random() < A1_CHANCE)


def resolved(ctx, execution, skill):
    """风压剑命中：2 个风元素微粒（0.3 秒一次），另有 67% 几率追加 1 个（1 秒一次）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'skill':
        return
    if ctx.ready('particles'):
        ctx.gate('particles', SKILL_PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(SKILL_PARTICLES, 'anemo')
    if ctx.ready('extra_particle'):
        ctx.gate('extra_particle', SKILL_EXTRA_PARTICLE_GATE_FRAMES, inclusive=True)
        if ctx.random() < SKILL_EXTRA_PARTICLE_CHANCE:
            ctx.particles(1, 'anemo')


def configure_period(ctx, execution, effect, period):
    if effect.effect_id != 'jean.field':
        return
    if period.count is None:
        period.count = FIELD_TICKS + 1   # 展开时一次 + 持续治疗
    # 领域的治疗与离开领域伤害沿用爆发施放时（第 0 帧，timings.json snapshot_frame）锁定的面板，
    # 而不是第 40 帧领域展开时（gcsim 整个爆发共用施放时的同一份 snap）。
    if execution.frozen() is not None:
        effect.stat_snapshot = execution.frozen()


def expire_period(ctx, key):
    if key != 'jean.field':
        return
    expire_in_place(ctx.world, 'field')
    if ctx.state is not None and ctx.state.c6_hits:
        ctx.state_event(StateEvent(source_id=ID, key='jean.c6', operation='refresh', duration=C6_DURATION))


def expire_state(ctx, key, target):
    name = key.removeprefix('jean.')
    if not key.startswith('jean.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    def on_particles(ctx, count, element):
        """二命：琴在场上时获得元素微粒或晶球，全队普通攻击攻击速度提升 15 秒。"""
        if constellation_level(ctx.member.character, ctx.member.constellation) < 2 or ctx.active_id != ctx.owner:
            return
        ctx.gate('c2', C2_DURATION * 60, inclusive=False)
        record_rule('c2', True, '获得元素微粒，全队攻击速度提升', speed=C2_ATTACK_SPEED)

    def party_attack_speed(ctx, actor):
        return 0 if ctx.ready('c2') else C2_ATTACK_SPEED / 100

    return BattleAdapter(normal_count=5, action_params={'skill': SKILL_PARAMS, 'burst': BURST_PARAMS},
                         adjust_timing=adjust_timing, sample_cast=sample_cast, prepare_hit=prepare_hit,
                         resolved=resolved, configure_period=configure_period, expire_period=expire_period,
                         expire_state=expire_state, on_particles=on_particles, party_attack_speed=party_attack_speed)
