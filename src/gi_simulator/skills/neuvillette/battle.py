"""那维莱特的时间相关特例：衡平推裁的蓄力与持续帧（可提前结束）、生命值消耗节奏、灵息之刺命中帧、产球、到期与六命。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import category
from gi_simulator.models.constellations import constellation_level
from .definition import (WINDUP, PICKUP_FRAME, EVAL_FRAMES, JUDGMENT_FRAMES, JUDGMENT_TICKS, DRAIN_START, MAX_PICKUP,
                         PARTICLE_GATE_FRAMES, PARTICLES, JUDGMENT_PARAMS, judgment_ticks, C6_EXTEND, C6_CHECK_INTERVAL,
                         C6_CHECK_WINDOW, C6_GATE_FRAMES)
from gi_simulator.skills.sourcewater import available_droplets, take_droplets
from .mechanics import expire_in_place

HEAL_DELAY = 5
WINDUP_FREE = ('normal', 'charged', 'skill', 'burst')
DRAIN_INTERVAL = 30
END_LAG = {'swap': 27, 'charged': 30, 'skill': 0, 'burst': 0, 'dash': 0, 'jump': 0}
END_LAG_DEFAULT = 51
# gcsim：charge[ticks=N] 提前结束后只能接这些动作（之后才允许普攻、重击、行走、切人）。
EARLY_CANCEL_NEXT = frozenset({'skill', 'burst', 'dash', 'jump'})
TICK_INTERVAL = JUDGMENT_TICKS[3] - JUDGMENT_TICKS[2]  # 第 3 次起每 25 帧


def _c6(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation) >= 6


# 本角色动作生成源水之滴的命中帧与数量（相对施放），用于判断重击吸收时是否已经落地。
DROPLET_HITS = {'skill': ((23, 3),), 'burst': ((95, 3), (135, 2), (154, 1))}
WINDOWS = (PICKUP_FRAME, WINDUP + PICKUP_FRAME)


def _gate(key, index, window=None):
    return f'droplet_{key}_{index}' + (f'_{window}' if window is not None else '')


def pending_droplets(ctx, window):
    """施放时尚未生成、但会在吸收帧（window 帧后）之前生成的源水之滴。"""
    total = 0
    for key, hits in DROPLET_HITS.items():
        for i, (_, count) in enumerate(hits):
            if not ctx.ready(_gate(key, i)) and ctx.ready(_gate(key, i, window)):
                total += count
    return total


def picked_droplets(ctx, windup):
    # 场上已有的（含希格雯生成的，见 skills/sourcewater.py）加吸收前会落地的本角色源水之滴
    available = available_droplets(ctx.world.character_states, ctx.owner) + pending_droplets(ctx, windup + PICKUP_FRAME)
    return min(MAX_PICKUP, available)


def judgment_start(ctx, previous):
    """衡平推裁开始的帧（相对施放）：前摇 + 吸收 + 剩余蓄力。"""
    windup = 0 if previous in WINDUP_FREE else WINDUP
    return windup + PICKUP_FRAME + EVAL_FRAMES[picked_droplets(ctx, windup)]


def judgment_timing(ctx, previous, timing):
    """衡平推裁的命中与衔接帧；返回是否提前结束（``ticks`` 少于 8 次）。"""
    start = judgment_start(ctx, previous)
    ticks = judgment_ticks(ctx.action_params)
    timing.hit_frames = [float(start + t) for t in ticks]
    early = len(ticks) < len(JUDGMENT_TICKS)
    # gcsim：提前结束时动作停在最后一次结算（接战技等无后摇）；完整时持续到 173 帧后按后摇衔接。
    end = start + (ticks[-1] if early else JUDGMENT_FRAMES)
    timing.duration_frames = float(end + END_LAG_DEFAULT)
    timing.transition_frames = {k: float(end + v) for k, v in END_LAG.items()}
    return early


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'charged_attack' and origins.get('hit_frames') == 'builtin':
        judgment_timing(ctx, previous, timing)
    elif key == 'charged_attack_short' and previous not in WINDUP_FREE:
        timing.hit_frames = [f + WINDUP for f in timing.hit_frames]
        timing.duration_frames += WINDUP
        timing.transition_frames = {k: v + WINDUP for k, v in timing.transition_frames.items()}
    elif key == 'skill' and origins.get('hit_frames') == 'builtin' and ctx.state is not None and not ctx.state.thorn_ready:
        timing.hit_frames = timing.hit_frames[:1]


def sample_cast(ctx, execution, judgment=None):
    """记录本次战技 / 爆发生成源水之滴的时刻；衡平推裁在吸收帧扣减源水之滴，之后第 40 帧起每 30 帧消耗生命值。

    ``judgment``：按帧战斗记录本次衡平推裁（开始帧、持续帧数、动作），六命延长时更新持续帧数。"""
    key = getattr(execution.action, 'key', '')
    if key in DROPLET_HITS:
        for i, (frame, _) in enumerate(DROPLET_HITS[key]):
            ctx.gate(_gate(key, i), frame, inclusive=False)
            for window in WINDOWS:
                ctx.gate(_gate(key, i, window), max(0, frame - window), inclusive=False)
        return
    if key != 'charged_attack':
        return
    start = execution.timing.hit_frames[0] - JUDGMENT_TICKS[0]
    windup, picked = next((w, n) for w in (0, WINDUP) for n in range(MAX_PICKUP + 1)
                          if w + PICKUP_FRAME + EVAL_FRAMES[n] == start)
    from .models import NeuvilletteInputs
    full = len(judgment_ticks(execution.action.params)) == len(JUDGMENT_TICKS)
    c6 = _c6(ctx) and full
    execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = NeuvilletteInputs(picked=picked,
                                                                                            deferred_final=c6)

    def pickup():
        take_droplets(ctx.world.character_states, ctx.owner, picked)
    # gcsim：生命值消耗持续到衡平推裁结束（173 帧，六命可延长；提前结束也不停），施放下一次衡平推裁时停止上一次的消耗。
    version = ctx.version('judgment')
    jstart = execution.start + start
    if judgment is None:
        judgment = {}
    judgment.update(execution=execution, start=jstart, dur=JUDGMENT_FRAMES, c6=c6)

    def current():
        return ctx.current('judgment', version)

    def drain():
        if current() and ctx.frame - jstart <= judgment['dur']:
            ctx.start_action('judgment_drain')
            ctx.schedule(ctx.frame + DRAIN_INTERVAL, drain)
    ctx.schedule(jstart + DRAIN_START, drain)
    pickup_frame = execution.start + windup + PICKUP_FRAME
    ctx.schedule(pickup_frame, pickup)
    for _ in range(picked):  # 每枚源水之滴在吸收 5 帧后治疗（gcsim）
        ctx.schedule(pickup_frame + HEAL_DELAY, lambda: ctx.start_action('droplet_heal'))
    if c6:
        start_c6(ctx, judgment, current)


def start_c6(ctx, judgment, current):
    """六命（gcsim c6DropletCheck / chargeJudgementTick）：衡平推裁开始后每 18 帧检查，剩余不足 60 帧时吸收 1 枚
    源水之滴并延长 60 帧（吸收 5 帧后治疗）。本动作只结算到第 153 帧那次，之后每 25 帧一次、最后在结束帧结算由此处
    发起；结束帧的那次排定后若又被延长则不结算，改由之后的各次继续。"""
    jstart = judgment['start']

    def check():
        rel = ctx.frame - jstart
        if not current() or rel > judgment['dur']:
            return
        if judgment['dur'] - rel <= C6_CHECK_WINDOW and available_droplets(ctx.world.character_states, ctx.owner):
            take_droplets(ctx.world.character_states, ctx.owner, 1)
            judgment['dur'] += round(C6_EXTEND * 60)
            ctx.log('judgment_extended', duration=judgment['dur'])
            ctx.schedule(ctx.frame + HEAL_DELAY, lambda: ctx.start_action('droplet_heal'))
        ctx.schedule(ctx.frame + C6_CHECK_INTERVAL, check)

    def wave():
        ctx.start_action('judgment_tick')

    def tick(rel, last):
        if not current() or rel > judgment['dur']:
            return
        if last:
            if rel == judgment['dur']:
                wave()
            return
        wave()
        queue_next(rel)

    def queue_next(rel):
        following = rel + TICK_INTERVAL
        ctx.schedule(jstart + following, lambda: tick(following, False))
        if following > judgment['dur']:
            end = judgment['dur']
            ctx.schedule(jstart + end, lambda: tick(end, True))

    ctx.schedule(jstart, check)
    last_own = JUDGMENT_TICKS[-2]
    ctx.schedule(jstart + last_own, lambda: current() and queue_next(last_own))


def judgment_end(judgment, execution, next_category):
    """六命延长后衡平推裁的结束帧（含后摇）；不是本次衡平推裁时返回 None。"""
    if judgment.get('execution') is not execution or not judgment.get('c6'):
        return None
    return judgment['start'] + judgment['dur'] + END_LAG.get(next_category, END_LAG_DEFAULT)


def c6_current(ctx, skill):
    """六命：衡平推裁命中时（2 秒一次）额外释放两道洪流，29 帧后命中。"""
    source = skill.source
    if (source is None or source.character_id != ctx.owner or source.key != 'judgment' or not _c6(ctx)
            or not ctx.ready('c6')):
        return
    ctx.gate('c6', C6_GATE_FRAMES, inclusive=True)
    ctx.schedule(ctx.frame, lambda: ctx.start_action('judgment_current'))


def resolved(ctx, execution, skill):
    c6_current(ctx, skill)
    source = skill.source
    if (source is not None and source.character_id == ctx.owner and source.key == 'skill'
            and ctx.ready('particles')):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        ctx.particles(PARTICLES, 'hydro')


def state_event(ctx, event):
    if event.key == 'neuvillette.c4_icd' and event.duration is not None:
        # gcsim internal/characters/neuvillette/cons.go:56,61（AddStatus 4 秒 + StatusIsActive）：
        # 到期当帧仍处于冷却，与显式模式共用 StateEvent，故在到期帧 +1 帧（priority=0）清除。
        version = ctx.version(event.key)

        def expire():
            if ctx.current(event.key, version):
                expire_state(ctx, event.key, None)

        ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + 1, expire, priority=0)
        return True
    return False


def expire_state(ctx, key, target):
    name = key.removeprefix('neuvillette.')
    if not key.startswith('neuvillette.') or not (name in ('droplets', 'thorn_icd', 'c4_icd') or name.startswith('glory_')):
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    # early：上一次衡平推裁按 ticks 提前结束，接战技、爆发、冲刺或跳跃之前不能普攻、重击、行走或切人（gcsim）。
    memory = {'early': False}
    judgment = {}

    def timing(ctx, key, previous, timing, origins):
        kind = category(key)
        if memory['early'] and kind in ('normal', 'charged', 'walk'):
            raise ValueError(f'neuvillette.{key}: an Equitable Judgment ended early by ticks must be followed by '
                             'a skill, burst, dash or jump')
        if kind in EARLY_CANCEL_NEXT:
            memory['early'] = False
        if key == 'charged_attack' and origins.get('hit_frames') == 'builtin':
            memory['early'] = judgment_timing(ctx, previous, timing)
            if _c6(ctx) and not memory['early']:
                timing.hit_frames = timing.hit_frames[:-1]  # 六命：结束帧那次由 start_c6 发起
            return
        adjust_timing(ctx, key, previous, timing, origins)

    def before_switch(ctx):
        if memory['early']:
            raise ValueError('neuvillette: cannot swap out after an Equitable Judgment ended early by ticks; '
                             'use a skill, burst, dash or jump first')

    def hold(ctx, execution, next_category):
        end = judgment_end(judgment, execution, next_category)
        return end if end is not None and end > ctx.frame else None

    return BattleAdapter(normal_count=3, adjust_timing=timing,
                         sample_cast=lambda ctx, execution: sample_cast(ctx, execution, judgment),
                         resolved=resolved, state_event=state_event, expire_state=expire_state,
                         before_switch=before_switch, hold_action=hold,
                         action_params={'charged_attack': JUDGMENT_PARAMS},
                         talent_categories={'charged_attack_short': 'normal', 'judgment_drain': 'normal',
                                            'droplet_heal': 'normal', 'judgment_tick': 'normal',
                                            'judgment_current': 'normal'})
