"""那维莱特的时间相关特例：衡平推裁的蓄力与持续帧（可提前结束）、生命值消耗节奏、灵息之刺命中帧、产球与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.timing import category
from .definition import (WINDUP, PICKUP_FRAME, EVAL_FRAMES, JUDGMENT_FRAMES, JUDGMENT_TICKS, DRAIN_START, MAX_PICKUP,
                         PARTICLE_GATE_FRAMES, PARTICLES, JUDGMENT_PARAMS, judgment_ticks)
from gi_simulator.skills.sourcewater import available_droplets, take_droplets
from .mechanics import expire_in_place

HEAL_DELAY = 5
WINDUP_FREE = ('normal', 'charged', 'skill', 'burst')
DRAIN_INTERVAL = 30
END_LAG = {'swap': 27, 'charged': 30, 'skill': 0, 'burst': 0, 'dash': 0, 'jump': 0}
END_LAG_DEFAULT = 51
# gcsim：charge[ticks=N] 提前结束后只能接这些动作（之后才允许普攻、重击、行走、切人）。
EARLY_CANCEL_NEXT = frozenset({'skill', 'burst', 'dash', 'jump'})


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


def sample_cast(ctx, execution):
    """记录本次战技 / 爆发生成源水之滴的时刻；衡平推裁在吸收帧扣减源水之滴，之后第 40 帧起每 30 帧消耗生命值。"""
    key = getattr(execution.action, 'key', '')
    if key in DROPLET_HITS:
        for i, (frame, _) in enumerate(DROPLET_HITS[key]):
            ctx.gate(_gate(key, i), frame)
            for window in WINDOWS:
                ctx.gate(_gate(key, i, window), max(0, frame - window))
        return
    if key != 'charged_attack':
        return
    start = execution.timing.hit_frames[0] - JUDGMENT_TICKS[0]
    windup, picked = next((w, n) for w in (0, WINDUP) for n in range(MAX_PICKUP + 1)
                          if w + PICKUP_FRAME + EVAL_FRAMES[n] == start)
    from .models import NeuvilletteInputs
    execution.inputs[ctx.owner] = ctx.world.character_inputs[ctx.owner] = NeuvilletteInputs(picked=picked)

    def pickup():
        take_droplets(ctx.world.character_states, ctx.owner, picked)
    # gcsim：生命值消耗持续到 173 帧（提前结束也不停），施放下一次衡平推裁时停止上一次的消耗。
    version = ctx.version('judgment')

    def drain():
        if ctx.current('judgment', version):
            ctx.start_action('judgment_drain')
    for offset in range(DRAIN_START, JUDGMENT_FRAMES + 1, DRAIN_INTERVAL):
        ctx.schedule(execution.start + start + offset, drain)
    pickup_frame = execution.start + windup + PICKUP_FRAME
    ctx.schedule(pickup_frame, pickup)
    for _ in range(picked):  # 每枚源水之滴在吸收 5 帧后治疗（gcsim）
        ctx.schedule(pickup_frame + HEAL_DELAY, lambda: ctx.start_action('droplet_heal'))


def resolved(ctx, execution, skill):
    source = skill.source
    if (source is not None and source.character_id == ctx.owner and source.key == 'skill'
            and ctx.ready('particles')):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(PARTICLES, 'hydro')


def expire_state(ctx, key, target):
    name = key.removeprefix('neuvillette.')
    if not key.startswith('neuvillette.') or not (name in ('droplets', 'thorn_icd') or name.startswith('glory_')):
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    # early：上一次衡平推裁按 ticks 提前结束，接战技、爆发、冲刺或跳跃之前不能普攻、重击、行走或切人（gcsim）。
    memory = {'early': False}

    def timing(ctx, key, previous, timing, origins):
        kind = category(key)
        if memory['early'] and kind in ('normal', 'charged', 'walk'):
            raise ValueError(f'neuvillette.{key}: an Equitable Judgment ended early by ticks must be followed by '
                             'a skill, burst, dash or jump')
        if kind in EARLY_CANCEL_NEXT:
            memory['early'] = False
        if key == 'charged_attack' and origins.get('hit_frames') == 'builtin':
            memory['early'] = judgment_timing(ctx, previous, timing)
            return
        adjust_timing(ctx, key, previous, timing, origins)

    def before_switch(ctx):
        if memory['early']:
            raise ValueError('neuvillette: cannot swap out after an Equitable Judgment ended early by ticks; '
                             'use a skill, burst, dash or jump first')

    return BattleAdapter(normal_count=3, adjust_timing=timing, sample_cast=sample_cast, resolved=resolved,
                         expire_state=expire_state, before_switch=before_switch,
                         action_params={'charged_attack': JUDGMENT_PARAMS},
                         talent_categories={'charged_attack_short': 'normal', 'judgment_drain': 'normal',
                                            'droplet_heal': 'normal'})
