"""行秋的时间相关特例：剑雨触发与限频、每波柄数对应的命中帧、虹剑势时长、雨帘剑治疗与到期。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import watch_normal_attacks
from gi_simulator.models.constellations import constellation_level
from .definition import (WAVE_GATE_FRAMES, WAVE_HIT_FRAME, ORBITAL_UNITS, ORBITAL_INTERVAL_FRAMES,
                         STANCE_ANIMATION_FRAMES)
from .mechanics import EXPIRY_KEYS, expire_in_place, wave_size


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'sword_rain' and ctx.state is not None:
        # 一波剑雨的所有剑同帧命中；柄数随波次变化。
        timing.hit_frames = [WAVE_HIT_FRAME] * wave_size(ctx.state, _cons(ctx))


def prepare_inputs(ctx, execution):
    """当前场上角色开始普通攻击时召唤剑雨，每 60 帧至多一次；持续普攻期间每 60 帧再召唤（gcsim）。"""
    watch_normal_attacks(ctx, execution, 'sword_rain', WAVE_GATE_FRAMES,
                         lambda: bool(ctx.state and ctx.state.stance_active),
                         lambda: ctx.schedule(ctx.frame, lambda: ctx.state.stance_active and ctx.start_action('sword_rain')),
                         delay_key='xingqiu', inclusive=True)


def heal(ctx, count):
    for _ in range(count):
        ctx.schedule(ctx.frame, lambda: ctx.state.pending_heals and ctx.start_action('rain_sword_heal'))


def start_orbital(ctx, event, clock):
    """雨帘剑环绕（gcsim applyOrbital）：重新设定结束时间；未在环绕中时，按事件给定的帧数开始 0 伤害的水元素命中。"""
    from .mechanics import record_rule
    clock['end'] = ctx.frame + round(event.duration * 60)
    if clock.get('active'):
        return
    clock['active'] = True
    version = ctx.version('orbital')
    ctx.assume('Xingqiu Rain Screen orbital applies 1U Hydro every 135 frames; the enemy is assumed in range (gcsim).')

    def tick():
        if not ctx.current('orbital', version):
            return
        if ctx.frame >= clock['end']:
            clock['active'] = False
            return
        record_rule('orbital', True, '雨帘剑环绕施加水元素', units=ORBITAL_UNITS)
        ctx.start_action('orbital')
        ctx.schedule(ctx.frame + ORBITAL_INTERVAL_FRAMES, tick)
    ctx.schedule(ctx.frame + int(event.amount or 0), tick)


def start_stance(ctx, event):
    """虹剑势：gcsim 在持续时间上另加 33 帧施放动画（AddStatus(burstKey, dur+33)），剑雨可在这段时间内继续触发。"""
    version = ctx.version('stance')

    def expire():
        if ctx.current('stance', version):
            expire_state(ctx, event.key, event.target_id)

    ctx.schedule(ctx.frame + math.ceil(event.duration * 60) + STANCE_ANIMATION_FRAMES, expire, priority=0)


def state_event(ctx, event, clock):
    if event.key == 'xingqiu.stance' and event.operation == 'refresh' and event.duration is not None:
        start_stance(ctx, event)
        return True
    if event.key == 'xingqiu.rain_heal' and event.operation == 'activate':
        heal(ctx, int(event.amount or 1))
        return True
    if event.key == 'xingqiu.orbital' and event.operation == 'refresh':
        start_orbital(ctx, event, clock)
        return True
    return False


def expire_state(ctx, key, target):
    name = key.removeprefix('xingqiu.')
    if not key.startswith('xingqiu.') or name not in EXPIRY_KEYS:
        return False
    heal(ctx, expire_in_place(ctx.world, name))
    return True


def battle_adapter():
    clock = {}  # 每场战斗一份：环绕结束帧与是否正在施加
    return BattleAdapter(normal_count=5, adjust_timing=adjust_timing, prepare_inputs=prepare_inputs,
                         state_event=lambda ctx, event: state_event(ctx, event, clock), expire_state=expire_state)
