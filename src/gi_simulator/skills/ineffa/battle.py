"""伊涅芙的时间相关特例：薇尔琪塔放电节奏与产球、雷暴云同步、追击延迟与状态到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (SKILL_SUMMON_FRAME, BURST_SUMMON_FRAME, DISCHARGE_FIRST, A1_DELAY_FRAMES,
                         C2_DELAY_FRAMES, C6_DELAY_FRAMES, PARTICLE_GATE_FRAMES, PARTICLE_CHANCE)
from .mechanics import EXPIRY_KEYS, expire_in_place


def configure_period(ctx, execution, effect, period):
    """首次放电在召唤后 42 帧：战技第 68 帧召唤，爆发第 111 帧重新召唤（锚点均为施放开始）。"""
    if effect.effect_id != 'ineffa.birgitta':
        return
    summon = BURST_SUMMON_FRAME if getattr(execution.action, 'key', '') == 'burst' else SKILL_SUMMON_FRAME
    period.first = summon + DISCHARGE_FIRST


def prepare_inputs(ctx, execution):
    # 每次放电前同步雷暴云是否存在（突破一）。
    if getattr(execution.action, 'key', '') == 'birgitta_tick' and ctx.state is not None:
        ctx.state.thundercloud = ctx.thundercloud


def resolved(ctx, execution, skill):
    """放电命中：0.3 秒内至多一次，66% 概率产生 1 个雷元素微粒（gcsim）。"""
    source = skill.source
    if source is None or source.character_id != ctx.owner or source.key != 'birgitta_discharge':
        return
    if not ctx.ready('particles'):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES)
    if ctx.random() < PARTICLE_CHANCE:
        ctx.particles(1, 'electro')


def followup_delay(ctx, followup, ordinal):
    key = followup.skill.source.key if followup.skill.source else ''
    return {'a1_discharge': A1_DELAY_FRAMES, 'c2_edict': C2_DELAY_FRAMES, 'c6_strike': C6_DELAY_FRAMES}.get(key)


def expire_period(ctx, key):
    if key == 'ineffa.birgitta':
        expire_in_place(ctx.world, 'birgitta')


def expire_state(ctx, key, target):
    name = key.removeprefix('ineffa.')
    if not key.startswith('ineffa.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=4, configure_period=configure_period, prepare_inputs=prepare_inputs,
                         resolved=resolved, followup_delay=followup_delay, expire_period=expire_period,
                         expire_state=expire_state)
