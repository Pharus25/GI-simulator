"""八重神子的时间相关特例：三次战技可使用次数、杀生樱落雷节奏与消失、爆发摧毁与突破一重置冷却、重击前摇、产球；
启示版的辉映同步、突破一额外落雷、星超导落雷延迟与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.skills.stellar import current_radiance
from .definition import (SKILL_CHARGES, SPAWN_FRAME, FIRST_TICK, TICK_INTERVAL, PARTICLE_GATE_FRAMES, THUNDERBOLT_FIRST,
                         THUNDERBOLT_INTERVAL, A1_STRIKE_DELAY, REVELATION_STRIKE_DELAY)
from .mechanics import (SAKURA_KEYS, EXPIRY_KEYS, expire_in_place, expire_status, record_rule, revealed,
                        sakura_effect_id, spawn_sakura)
from .models import YaeMikoInputs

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


def sync_radiance(ctx):
    value = current_radiance(ctx)
    if ctx.state is not None and ctx.state.radiance != value:
        ctx.state.radiance = value


def prepare_inputs(ctx, execution):
    sync_radiance(ctx)
    if execution.actor == ctx.owner:
        ctx.world.character_inputs[ctx.owner] = YaeMikoInputs(defer=True)


def spawn(ctx):
    """杀生樱出现（施放后第 34 帧）：摧毁多出的最早一株；启示版突破一此时安排额外落雷。"""
    if ctx.state is None or not ctx.state.pending:
        return
    removed = spawn_sakura(ctx.state)
    if removed is None:
        return
    ctx.cancel_period(sakura_effect_id(removed))
    if revealed(ctx.member) and ctx.member.character.ascension >= 1:
        a1_strike(ctx)


def a1_strike(ctx):
    """启示版突破一：已有 3 株杀生樱时新杀生樱出现，按此时的辉映状态决定落雷种类，64 帧后命中（gcsim）。"""
    key = 'a1_stellar' if current_radiance(ctx) == 'stellar_conduct' else 'a1_strike'
    ctx.schedule(ctx.frame + A1_STRIKE_DELAY, lambda: ctx.start_action(key))


def sample_cast(ctx, execution):
    """施放战技：第 34 帧杀生樱出现。施放天狐显真：原版摧毁全部已出现的杀生樱（停止落雷），启示版保留；
    突破一每株杀生樱重置一次战技冷却。"""
    key = getattr(execution.action, 'key', '')
    if ctx.state is None or execution.actor != ctx.owner:
        return
    if key.startswith('normal_attack_') or key == 'charged_attack':
        # gcsim 在出手时锁定普攻与重击的面板（QueueAttack 快照延迟为 0，命中在其后）。
        ctx.freeze_stats(execution)
    if key == 'skill':
        ctx.schedule(ctx.frame + SPAWN_FRAME, lambda: spawn(ctx))
    if key != 'burst':
        return
    for slot in ctx.state.sakura:
        if not revealed(ctx.member):
            ctx.cancel_period(sakura_effect_id(slot))
        if ctx.member.character.ascension >= 1:
            ctx.reduce_cooldown('skill', 10 ** 6)
            record_rule('a1', True, '天狐霆雷：重置一次战技冷却')


def configure_period(ctx, execution, effect, period):
    if effect.effect_id.startswith(SAKURA_PREFIX):
        period.first, period.interval, period.count = SPAWN_FRAME + FIRST_TICK, TICK_INTERVAL, None


def expire_period(ctx, key):
    if key.startswith(SAKURA_PREFIX):
        expire_in_place(ctx.world, int(key.removeprefix(SAKURA_PREFIX)))


def expire_state(ctx, key, target):
    name = key.removeprefix('yaemiko.')
    if not key.startswith('yaemiko.') or name not in EXPIRY_KEYS:
        return False
    expire_status(ctx.world, name)
    return True


def followup_delay(ctx, followup, ordinal):
    """启示版：强化落雷命中 12 帧后造成星超导伤害（gcsim）。"""
    source = followup.skill.source
    return REVELATION_STRIKE_DELAY if source is not None and source.key == 'revelation_stellar' else None


def resolved(ctx, execution, skill):
    """杀生樱落雷每次命中产 1 个雷元素微粒，2.5 秒一次（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key not in SAKURA_KEYS:
        return
    if ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES)
        ctx.particles(1, 'electro')


def battle_adapter():
    return BattleAdapter(normal_count=3, charges=charges, adjust_timing=adjust_timing, prepare_inputs=prepare_inputs,
                         sample_cast=sample_cast, configure_period=configure_period, expire_period=expire_period,
                         expire_state=expire_state, followup_delay=followup_delay, resolved=resolved)
