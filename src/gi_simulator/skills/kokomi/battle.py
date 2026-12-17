"""珊瑚宫心海的时间相关特例：化海月存在时间与突破一重置、重击前摇、一命游鱼、产球、四命回能、退场与到期。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.actions import ActionEffects
from gi_simulator.models.battle import AttachmentConfig
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.events import EnergyEvent
from .definition import (C4_ENERGY, C4_ICD, C4_NAME, JELLYFISH_EXTRA_FRAMES, A1_REFRESH_DELAY, A1_EXTRA_FRAMES,
                         DEFINITION)
from .mechanics import EXPIRY_KEYS, expire_in_place, leave_field, record_rule

# gcsim：处于普攻状态时衔接重击省去 14 帧前摇。
CHARGED_WINDUP = 14
# gcsim：化海月命中时 67% 几率产生 1 个水元素微粒，1 秒内只判定一次。
PARTICLE_CHANCE = 0.67
PARTICLE_GATE_FRAMES = 60


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'charged_attack' and previous == 'normal':
        timing.hit_frames = [f - CHARGED_WINDUP for f in timing.hit_frames]
        timing.duration_frames -= CHARGED_WINDUP
        timing.transition_frames = {k: v - CHARGED_WINDUP for k, v in timing.transition_frames.items()}
    state = ctx.state
    if key == 'normal_attack_3' and _cons(ctx) >= 1 and state is not None and state.garment_active:
        # 一命游鱼与第三段同时命中，不计入普攻的元素附着冷却。
        timing.hit_frames = [*timing.hit_frames, timing.hit_frames[-1]]
        timing.hit_applications = {**timing.hit_applications,
                                   1: AttachmentConfig(icd_frames=0, icd_group='kokomi.c1')}


def _jellyfish_end(ctx, frames):
    """把化海月的结束时刻改为 ``frames`` 帧之后（仍按原节奏每 120 帧一跳）。"""
    period = ctx.get_period('kokomi.jellyfish')
    if period is None:
        return
    period['end'] = ctx.frame + frames
    ctx.schedule(period['end'], lambda: ctx.expire_period('kokomi.jellyfish', period), priority=0)


def refresh_period(ctx, effect, previous):
    if effect.effect_id != 'kokomi.jellyfish' or ctx.state is None:
        return False
    if previous is None or previous['end'] <= ctx.frame or not ctx.state.garment_active:
        return False
    if getattr(ctx.world.action, 'key', '') != 'burst':
        return False
    # 突破一：爆发第 46 帧（本动作生效帧之后）把剩余存在时间重置为 12 秒。
    duration = round(effect.duration * 60) + A1_EXTRA_FRAMES

    def refresh():
        if ctx.get_period('kokomi.jellyfish') is previous and previous['end'] > ctx.frame:
            _jellyfish_end(ctx, duration)
            record_rule('a1', True, '化海月存在时间重置', end_frame=previous['end'])
    ctx.schedule(ctx.frame + A1_REFRESH_DELAY, refresh)
    return True


def configure_period(ctx, execution, effect, period):
    if effect.effect_id == 'kokomi.jellyfish':
        ctx.schedule(ctx.frame, lambda: _jellyfish_end(
            ctx, round(effect.duration * 60) + JELLYFISH_EXTRA_FRAMES - (ctx.frame - execution.start)))


def expire_period(ctx, key):
    if key == 'kokomi.jellyfish':
        expire_in_place(ctx.world, 'jellyfish')


def resolved(ctx, execution, skill):
    source = skill.source
    if source is None or source.character_id != ctx.owner:
        return
    if source.key == 'jellyfish' and ctx.ready('particles'):
        ctx.gate('particles', PARTICLE_GATE_FRAMES, inclusive=True)
        if ctx.random() < PARTICLE_CHANCE:
            ctx.particles(1, 'hydro')
    state = ctx.state
    if (_cons(ctx) >= 4 and state is not None and state.garment_active and skill.damage_type == 'normal'
            and ctx.ready('c4')):
        ctx.gate('c4', round(C4_ICD * 60), inclusive=True)
        ctx.run_effects(ActionEffects(energy_events=[EnergyEvent(
            kind='direct_energy', source_id=ctx.owner, target_id=ctx.owner, amount=C4_ENERGY,
            reason=C4_NAME)]), C4_NAME)
        record_rule('c4', True, '普通攻击命中恢复元素能量', energy=C4_ENERGY)


def before_switch(ctx):
    leave_field(ctx.world)


def expire_state(ctx, key, target):
    name = key.removeprefix('kokomi.')
    if not key.startswith('kokomi.') or name not in EXPIRY_KEYS:
        return False
    expire_in_place(ctx.world, name)
    return True


def battle_adapter():
    return BattleAdapter(normal_count=3, adjust_timing=adjust_timing, refresh_period=refresh_period,
                         configure_period=configure_period, expire_period=expire_period, resolved=resolved,
                         before_switch=before_switch, expire_state=expire_state)
