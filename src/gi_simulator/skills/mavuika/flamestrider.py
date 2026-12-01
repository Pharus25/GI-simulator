"""驰轮车重击（gcsim ``BikeCharge``）：转圈命中、终结与前摇省略；纯计算，不推进时钟。

驰轮车约每 45 帧转一圈，敌人进入转圈判定范围时命中（同一敌人两次命中至少间隔 42 帧）；松开或持续时间、夜魂值
到达上限时打出终结（开始终结后 45 帧命中）。单目标站位同甘雨与 gcsim 对照：玩家在原点面向敌人，敌人位于前方
2.4 米、半径 2；转圈判定范围按 gcsim 的近似（以距玩家 4 米处为圆心、半径 3 的圆，绕玩家旋转）。

帧均为绝对帧；函数按 gcsim 的同名计算逐行移植（含其坐标约定），以便逐段对照。
"""
import math
from dataclasses import dataclass, field

STARTUP_HIT = 34          # 完整前摇时转圈判定从第 34 帧开始
HIT_ICD = 42              # 同一敌人两次命中的最短间隔
SPIN_FRAMES = 45          # 约 45 帧转一圈
MIN_DURATION = 50         # 新开始的重击至少 50 帧后才能终结
MAX_DURATION = 375        # 至多 375 帧，之后强制终结
FINAL_HITMARK = 45        # 开始终结后命中
MAX_BUFFERED = 15         # 从冲刺、普攻、爆发等接重击时至多省略的前摇
QUADRANT_FRAMES = (9, 7, 15, 14)             # 第四、三、二、一象限各自的帧数（转速不均匀）
HITBOX_RADIUS = 3.0
SPIN_OFFSET = 4.0
ENEMY_DISTANCE = 2.4
ENEMY_RADIUS = 2.0
FINAL_ANIMATION = 74      # 终结动画（接普攻）
FINAL_FRAMES = {'normal': 74, 'walk': 73, 'burst': 45, 'dash': 45, 'jump': 45, 'swap': 45, 'skill': 45}
# 持续中接这些动作时立即中断（不打终结；接重击为续转），其他动作先打完终结。
CANCEL_CATEGORIES = frozenset({'charged', 'burst', 'skill', 'dash', 'jump', 'swap'})
DASH_FRAMES = 24          # 驰轮车冲刺接冲刺、行走等
DASH_TRAVEL = 6           # 冲刺默认第 6 帧命中（gcsim travel，2–24）
LOCKOUT_START = 79        # 完整前摇的重击自第 79 帧起每圈有 9 帧不能冲刺取消重击（gcsim cdcLockout）
LOCKOUT_FRAMES = 9


def _angle_to_frame(theta):
    theta = (theta + 360) % 360
    if theta >= 270:
        quadrant, spin, accumulated = 3, 0, 0
    elif theta >= 180:
        quadrant, spin, accumulated = 2, 1, QUADRANT_FRAMES[0]
    elif theta >= 90:
        quadrant, spin, accumulated = 1, 2, QUADRANT_FRAMES[1] + QUADRANT_FRAMES[0]
    else:
        quadrant, spin, accumulated = 0, 3, sum(QUADRANT_FRAMES[:3])
    if accumulated > 0:
        accumulated -= 1
    offset = QUADRANT_FRAMES[spin] + (theta - quadrant * 90.0) / (-90 / QUADRANT_FRAMES[spin])
    return accumulated + int(math.copysign(math.floor(abs(offset) + .5), offset))  # Go math.Round


def collision_frames(distance=ENEMY_DISTANCE, radius=ENEMY_RADIUS):
    """转圈中敌人处于判定范围内的起止帧（gcsim ``BikeHitboxIntersectionAngles``，敌人在正前方）。"""
    inner, outer = SPIN_OFFSET - HITBOX_RADIUS, SPIN_OFFSET + HITBOX_RADIUS
    if distance + radius <= inner or distance - radius >= outer:
        return None
    if radius - distance > inner:
        return 0, SPIN_FRAMES
    radii = HITBOX_RADIUS + radius
    theta = math.degrees(math.acos((SPIN_OFFSET ** 2 + distance ** 2 - radii ** 2) / (2 * SPIN_OFFSET * distance)))
    return _angle_to_frame(90 + theta), _angle_to_frame(90 - theta)


COLLISION = collision_frames()


def finisher_delay(spin_frame):
    """转圈中有 20 帧不能开始终结（gcsim ``GetCAFDelay``）。"""
    if spin_frame < 10:
        return 10 - spin_frame
    if spin_frame >= 35:
        return 55 - spin_frame
    return 0


@dataclass
class ChargeState:
    """一次驰轮车重击（gcsim ``ChargeState``）：开始帧、省略的前摇、累计帧数、上次命中（重击帧坐标）、当前段；
    ``ended``：这次重击结束（被中断或终结命中）的帧。"""
    start: int
    skipped: int
    elapsed: int = 0
    last_hit: int = 0
    src: int = 0
    ended: int | None = None


@dataclass
class Segment:
    """一段重击动作：命中（绝对帧, 'cyclic' | 'final'）、可接各类动作的帧、动画结束帧；
    ``auto_final``：未续转或中断时在该帧开始终结；``final_at``：本段包含的终结命中帧；``nightsoul_exit``：夜魂值在该帧耗尽。"""
    hits: list = field(default_factory=list)
    release: dict = field(default_factory=dict)
    animation: int = 0
    auto_final: int | None = None
    final_at: int | None = None
    nightsoul_exit: int | None = None


def _valid_frames(ca, now, duration, last_hit, collision=COLLISION):
    """gcsim ``CalculateValidCollisionFrames``：``duration`` 内各次命中相对本段开始的帧。"""
    current = STARTUP_HIT
    since_start = now - (ca.start - ca.skipped)
    since_hit = since_start - last_hit
    if since_start >= current:
        current = since_start
        if since_hit < HIT_ICD:
            current += HIT_ICD - since_hit
    total = current
    current %= SPIN_FRAMES
    start, end = collision
    frames = []
    while total <= duration + ca.elapsed:
        check = -1
        if start <= end:
            if current > end:
                current -= SPIN_FRAMES
                total += start - current
                current = start
            elif current < start:
                total += start - current
                current = start
            if start <= current <= end:
                check = total - since_start
        else:
            if end < current < start:
                total += start - current
                current = start
            if current >= start or current <= end:
                check = total - since_start
        if now == ca.start:
            check += ca.skipped
        if 0 <= check <= duration:
            frames.append(check)
        total += HIT_ICD
        current = (current + HIT_ICD) % SPIN_FRAMES
    return frames


def _hold(ca, now, duration, skipped):
    """gcsim ``HoldBikeChargeAttack``：``duration`` 内的转圈命中（绝对帧）。"""
    last = ca.last_hit
    frames = _valid_frames(ca, now, duration, last)
    if frames:
        ca.last_hit = last + frames[-1] + (ca.elapsed - last)
    return [(now + f - skipped, 'cyclic') for f in frames]


def _count(ca, now, skipped, nightsoul):
    """gcsim ``CountBikeChargeAttack``：转到下一次命中为止，返回 (时长, 命中)。"""
    duration = min(nightsoul + skipped, MAX_DURATION - ca.elapsed)
    if ca.start == now:
        duration = max(MIN_DURATION, duration)
    frames = _valid_frames(ca, now, duration, ca.last_hit)
    if frames:
        duration = frames[0]
    return duration, _hold(ca, now, duration, skipped)


def final(ca, now, frames, skipped, nightsoul):
    """gcsim ``BikeChargeAttackFinal``：等到可以终结的角度（新开始的重击至少 50 帧），其间照常转圈命中，
    再过 45 帧终结命中。``frames`` 为本段已转的帧数（强制终结时）。"""
    elapsed = ca.elapsed + frames
    delay = finisher_delay(elapsed % SPIN_FRAMES) if elapsed > 0 else MIN_DURATION
    frames += delay
    segment = Segment(hits=_hold(ca, now, delay, skipped))
    segment.final_at = now + FINAL_HITMARK + frames
    segment.hits.append((segment.final_at, 'final'))
    segment.release = {k: now + v + frames for k, v in FINAL_FRAMES.items()}
    segment.animation = now + FINAL_ANIMATION + frames
    if nightsoul <= FINAL_HITMARK + frames:
        segment.nightsoul_exit = now + nightsoul
    return segment


def windup_skip(previous, frame, buffered=MAX_BUFFERED):
    """gcsim ``GetSkippedWindupFrames``：``previous`` 为开始时仍在进行的玛薇卡动作 (类别, 动作键, 开始帧)，
    没有时为 None（待机、切人、跳跃等不省略前摇）。"""
    skipped = 0
    if previous is not None:
        kind, key, start = previous
        if kind in ('dash', 'normal', 'charged'):
            skipped = MAX_BUFFERED
        elif kind == 'burst':
            skipped = 0 if buffered == 0 else MAX_BUFFERED
        elif kind == 'skill':
            # 战技施放后 60 帧的再次施放冷却（长按在第 24 帧开始）期间：剩余超过 45 帧时省略 13 帧。
            begin = start + (24 if key == 'skill_hold' else 0)
            if begin <= frame < begin + 60:
                skipped = 13 if begin + 60 - frame > 45 else MAX_BUFFERED
        elif 'plunge' in kind:
            skipped = 13
    return min(skipped, buffered)


def segment(ca, now, params, skipped, nightsoul):
    """一段重击动作（gcsim ``BikeCharge``）。``ca`` 为继续中的重击，None 时以 ``skipped`` 前摇开始新的重击；
    ``params``：``hold=N`` 续转 N 帧（至多一圈；新开始的重击忽略）、``final=1`` 立即终结；不指定时转到下一次命中。
    返回 (重击状态, 本段)。"""
    if ca is None:
        ca = ChargeState(start=now, skipped=skipped)
    else:
        skipped = 0
    ca.src = now
    if params.get('final', 0):
        return ca, final(ca, now, 0, skipped, nightsoul)
    hold = params.get('hold', 0)
    if hold > 0 and ca.elapsed > 0:
        duration = min(hold, SPIN_FRAMES, nightsoul, MAX_DURATION - ca.elapsed)
        hits = _hold(ca, now, duration, skipped)
    else:
        duration, hits = _count(ca, now, skipped, nightsoul)
    ca.elapsed += duration
    duration -= skipped
    if duration >= nightsoul or ca.elapsed >= MAX_DURATION:
        forced = final(ca, now, duration, skipped, nightsoul)
        forced.hits = hits + forced.hits
        return ca, forced
    delay = finisher_delay(ca.elapsed % SPIN_FRAMES)
    release = {k: now + duration for k in CANCEL_CATEGORIES}
    for kind, frames in FINAL_FRAMES.items():
        release.setdefault(kind, now + duration + delay + frames)
    return ca, Segment(hits=hits, release=release, animation=now + duration + delay + FINAL_ANIMATION,
                       auto_final=now + duration + 1)


def dash(params):
    """驰轮车冲刺（gcsim ``Dash``）：返回 (命中帧或 None, 衔接帧)。``travel=N`` 命中帧（2–24），``collision=0`` 不造成伤害
    （衔接按 2 帧），``charge_cancel=1`` 接重击的衔接改为命中帧。"""
    travel = min(max(params.get('travel', DASH_TRAVEL), 2), 24)
    collision = params.get('collision', 1)
    if not collision:
        travel = 2
    release = {'charged': max(20, travel), 'normal': max(18, travel), 'skill': max(20, travel),
               'burst': max(20, travel), 'swap': travel, 'jump': travel}
    if params.get('charge_cancel', 0):
        release['charged'] = travel
    return (travel if collision else None), release


def lockout(ca, frame):
    """``frame`` 是否处于不能冲刺取消重击的锁定中：完整前摇的第 79 帧起每 45 帧锁定 9 帧，至重击结束为止。"""
    if ca is None:
        return False
    anchor = ca.start + LOCKOUT_START - ca.skipped
    if frame < anchor:
        return False
    tick = anchor + (frame - anchor) // SPIN_FRAMES * SPIN_FRAMES
    return frame - tick < LOCKOUT_FRAMES and (ca.ended is None or tick <= ca.ended)


def nightsoul_frames(points, frame, drain_start, crucible_end=None):
    """gcsim ``GetRemainingNightSoulDuration``：按重击中每 6 帧 1.1 点估计夜魂值还能维持的帧数（死生之炉期间加上其剩余时间）。"""
    frames = math.ceil(points / 1.1) * 6 - (frame - drain_start) % 6
    if crucible_end is not None and crucible_end > frame:
        frames += crucible_end - frame
    return frames
