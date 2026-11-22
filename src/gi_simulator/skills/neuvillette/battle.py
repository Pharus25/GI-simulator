"""那维莱特的时间相关特例：衡平推裁的蓄力与持续帧、生命值消耗节奏、灵息之刺命中帧、产球与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (WINDUP, PICKUP_FRAME, EVAL_FRAMES, JUDGMENT_FRAMES, JUDGMENT_TICKS, DRAIN_START, MAX_PICKUP,
                         PARTICLE_GATE_FRAMES, PARTICLES)
from .mechanics import expire_in_place

HEAL_DELAY = 5
WINDUP_FREE = ('normal', 'charged', 'skill', 'burst')
DRAIN_INTERVAL = 30
END_LAG = {'swap': 27, 'charged': 30, 'skill': 0, 'burst': 0, 'dash': 0, 'jump': 0}
END_LAG_DEFAULT = 51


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
    available = (ctx.state.droplets if ctx.state is not None else 0) + pending_droplets(ctx, windup + PICKUP_FRAME)
    return min(MAX_PICKUP, available)


def judgment_start(ctx, previous):
    """衡平推裁开始的帧（相对施放）：前摇 + 吸收 + 剩余蓄力。"""
    windup = 0 if previous in WINDUP_FREE else WINDUP
    return windup + PICKUP_FRAME + EVAL_FRAMES[picked_droplets(ctx, windup)]


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'charged_attack' and origins.get('hit_frames') == 'builtin':
        start = judgment_start(ctx, previous)
        end = start + JUDGMENT_FRAMES
        timing.hit_frames = [float(start + t) for t in JUDGMENT_TICKS]
        timing.duration_frames = float(end + END_LAG_DEFAULT)
        timing.transition_frames = {k: float(end + v) for k, v in END_LAG.items()}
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
        ctx.state.droplets -= min(picked, ctx.state.droplets)
    pickup_frame = execution.start + windup + PICKUP_FRAME
    ctx.schedule(pickup_frame, pickup)
    for _ in range(picked):  # 每枚源水之滴在吸收 5 帧后治疗（gcsim）
        ctx.schedule(pickup_frame + HEAL_DELAY, lambda: ctx.start_action('droplet_heal'))
    for offset in range(DRAIN_START, JUDGMENT_FRAMES + 1, DRAIN_INTERVAL):
        ctx.schedule(execution.start + start + offset, lambda: ctx.start_action('judgment_drain'))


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
    return BattleAdapter(normal_count=3, adjust_timing=adjust_timing, sample_cast=sample_cast, resolved=resolved,
                         expire_state=expire_state,
                         talent_categories={'charged_attack_short': 'normal', 'judgment_drain': 'normal',
                                            'droplet_heal': 'normal'})
