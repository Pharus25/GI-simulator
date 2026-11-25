"""娜维娅的时间相关特例：两次战技可用次数、长按吸取晶片、射击帧随弹片数变化、流涌之刃与支援炮击的节奏、产球、
一命缩短爆发冷却与状态到期（参考 gcsim）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.constellations import constellation_level
from .definition import (SHOT_FIRE_FRAMES, PULL_FIRST_FRAME, PULL_INTERVAL, PULL_TRAVEL_FRAMES, ARKHE_GATE_DELAY,
                         ARKHE_HIT_DELAY, CANNON_START, C2_CANNON_GATE, PARTICLE_COUNTS, PARTICLE_GATE_FRAMES,
                         SHRAPNEL_MAX, SHRAPNEL_COUNTED, C1_BURST_CDR, DEFINITION, cannon_offsets)
from .mechanics import EXPIRY_KEYS, SKILL_CASTS, expire_in_place, record_rule

SKILL_CHARGES = 2
SNAPSHOT_AT_CAST = ('skill', 'skill_hold', 'cannon', 'c2_cannon')
N3_SNAPSHOT_FRAME = 29  # gcsim：普攻第三段在最早可取消帧（第 29 帧）锁定面板，三次命中在第 31/39/48 帧
# 消耗至少 3 枚弹片时的战技动作帧（gcsim skillFrames[*][1]）：(总帧数, 衔接帧)。
SKILL_FRAMES_FULL = {
    'skill': (41, {'normal': 40, 'dash': 26, 'jump': 24, 'walk': 39, 'swap': 40}),
    'skill_hold': (73, {'normal': 73, 'dash': 56, 'jump': 56, 'walk': 70, 'swap': 71}),
}


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def charges(ctx, key):
    return SKILL_CHARGES if key == 'skill' else 1


def _pull_frames(start, key):
    fire = start + SHOT_FIRE_FRAMES[key]
    return fire, range(start + PULL_FIRST_FRAME, fire, PULL_INTERVAL)


def _pullable(shard, frame, fire):
    arrival = frame + PULL_TRAVEL_FRAMES
    return arrival < fire and arrival >= shard.pickup and frame < shard.expires


def pull_shards(ctx, start, key):
    """长按：第 12 帧起每 30 帧吸取晶片，在射击前到达（且已可拾取）的由当前场上角色（娜维娅）拾取（gcsim pullCrystals）。"""
    fire, frames = _pull_frames(start, key)

    def pull(frame):
        for shard in ctx.crystallize_shards():
            if _pullable(shard, frame, fire):
                ctx.schedule(frame + PULL_TRAVEL_FRAMES, lambda identity=shard.identity: ctx.pick_up_crystallize(identity))
    for frame in frames:
        ctx.schedule(frame, lambda frame=frame: pull(frame))


def adjust_timing(ctx, key, previous, timing, origins):
    """射击时有至少 3 枚弹片的战技动作更长（gcsim）；长按按施放时可吸取的晶片预估。"""
    if key not in SKILL_FRAMES_FULL:
        return
    count = ctx.state.shrapnel
    if key == 'skill_hold':
        fire, frames = _pull_frames(ctx.frame, key)
        shards = ctx.crystallize_shards()
        count += sum(any(_pullable(s, f, fire) for f in frames) for s in shards)
    if min(count, SHRAPNEL_MAX) < SHRAPNEL_COUNTED:
        return
    duration, transitions = SKILL_FRAMES_FULL[key]
    if origins.get('duration_frames') == 'builtin':
        timing.duration_frames = duration
    for name, value in transitions.items():
        if origins.get('transition_frames.' + name, 'builtin') == 'builtin':
            timing.transition_frames[name] = value


def battle_adapter():
    pulled = set()

    def prepare_inputs(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if (execution.actor != ctx.owner or key != 'skill_hold' or execution.background
                or execution.start != ctx.frame or id(execution) in pulled):
            return
        pulled.add(id(execution))
        pull_shards(ctx, execution.start, key)

    def sample_cast(ctx, execution):
        key = getattr(execution.action, 'key', '')
        if execution.actor != ctx.owner:
            return
        if key in SNAPSHOT_AT_CAST:
            # gcsim：晶弹在射击时、炮击在发射时锁定面板，命中晚于快照。
            ctx.freeze_stats(execution)
        elif key == 'normal_attack_3':
            ctx.schedule(execution.start + N3_SNAPSHOT_FRAME, lambda: ctx.freeze_stats(execution), priority=0)
        if key in SKILL_CASTS:
            count = ctx.state.shrapnel
            used = min(count, SHRAPNEL_COUNTED)
            if _cons(ctx) >= 1 and used:
                ctx.reduce_cooldown('burst', used * C1_BURST_CDR * 60)
            if ctx.ready('arkhe'):
                # 射击时判定冷却，28 帧后进入 7 秒冷却（等价于从射击起门控 28 + 420 帧），再过 36 帧命中。
                interval = DEFINITION.named_parameter('arkhe_interval', execution.action.level)
                ctx.gate('arkhe', ARKHE_GATE_DELAY + round(interval * 60))
                ctx.state.blade_shrapnel = count
                ctx.schedule(ctx.frame + ARKHE_GATE_DELAY + ARKHE_HIT_DELAY, lambda: ctx.start_action('arkhe'))
            else:
                record_rule('arkhe', False, '流涌之刃冷却中')
        elif key == 'burst':
            for offset in cannon_offsets():
                ctx.schedule(execution.start + CANNON_START + offset, lambda: ctx.start_action('cannon'))

    def resolved(ctx, execution, skill):
        source = skill.source
        if source is None or source.character_id != ctx.owner or not source.key.startswith('shot_'):
            return
        if ctx.ready('particles'):
            ctx.gate('particles', PARTICLE_GATE_FRAMES)
            ctx.particles(PARTICLE_COUNTS[ctx.random() >= 0.5], 'geo')
        if ctx.state.c2_ready and ctx.ready('c2'):
            ctx.gate('c2', C2_CANNON_GATE)
            ctx.schedule(ctx.frame, lambda: ctx.start_action('c2_cannon'))

    def expire_state(ctx, key, target):
        name = key.removeprefix('navia.')
        if not key.startswith('navia.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name)
        return True

    return BattleAdapter(normal_count=4, charges=charges, adjust_timing=adjust_timing, prepare_inputs=prepare_inputs,
                         sample_cast=sample_cast, resolved=resolved, expire_state=expire_state)
