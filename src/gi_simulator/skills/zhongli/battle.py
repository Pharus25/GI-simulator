"""钟离的时间相关特例：岩脊共鸣节奏、长按时的岩脊伤害附着、产球、岩脊消失。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from .definition import (DEFINITION, HOLD_FRAME, PRESS_STELE_FRAME, SHIELD_NAME, RESONANCE_INTERVAL, RESONANCE_TICKS, PARTICLE_GATE_FRAMES,
                         PARTICLE_CHANCE)
from .mechanics import STELE_EFFECTS, jade_shield, owner, stele_expired


def adjust_timing(ctx, key, previous, timing, origins):
    """长按：长按伤害（1U）与新岩脊（2U）同帧；岩脊已达上限时只有长按伤害。"""
    if key != 'skill_hold' or origins.get('hit_frames') != 'builtin':
        return
    from .mechanics import max_steles
    if ctx.state is not None and ctx.state.steles >= max_steles(ctx.member):
        timing.hit_frames = timing.hit_frames[:1]
        timing.hit_applications = {}
    else:
        timing.hit_applications = {1: AttachmentConfig(aura_units=2)}


def configure_period(ctx, execution, effect, period):
    if effect.effect_id in STELE_EFFECTS:
        # 点按的周期锚点是施放起点；长按的锚点是其生效帧（第 48 帧，即创造岩脊的帧）。
        hold = getattr(execution.action, 'key', '') == 'skill_hold'
        period.first = RESONANCE_INTERVAL if hold else PRESS_STELE_FRAME + RESONANCE_INTERVAL
        period.interval, period.count = RESONANCE_INTERVAL, RESONANCE_TICKS


def resolved(ctx, execution, skill):
    """岩脊创造与共鸣命中：1.5 秒内一次，50% 概率 1 个岩元素微粒（gcsim）。"""
    source = skill.source
    if (source is None or source.character_id != ctx.owner or source.key not in ('stele', 'resonance')
            or not ctx.ready('particles')):
        return
    ctx.gate('particles', PARTICLE_GATE_FRAMES)
    if ctx.random() < PARTICLE_CHANCE:
        ctx.particles(1, 'geo')


def expire_period(ctx, key):
    if key in STELE_EFFECTS:
        stele_expired(ctx.world)


def initialize(ctx, supplied):
    if ctx.state is not None:
        ctx.state.defer_shield = True


def sample_cast(ctx, execution):
    """长按：gcsim 在第 48 帧先结算长按伤害与岩脊初始伤害，再形成玉璋护盾，两段都吃不到护盾减抗与岩共鸣。"""
    if execution.actor != ctx.owner or execution.background or getattr(execution.action, 'key', '') != 'skill_hold':
        return
    level = DEFINITION.action_level(ctx.world, 'combat2')

    def shield():
        effects = ActionEffects()
        index, _ = owner(ctx.world)
        jade_shield(ctx.world, effects, level, index)
        ctx.run_effects(effects, SHIELD_NAME)
    # 优先级 2：排在同帧的两段命中与动作收尾之后。
    ctx.schedule(execution.start + HOLD_FRAME, shield, priority=2)


def battle_adapter():
    return BattleAdapter(normal_count=6, adjust_timing=adjust_timing, configure_period=configure_period,
                         initialize=initialize, sample_cast=sample_cast, resolved=resolved,
                         expire_period=expire_period)
