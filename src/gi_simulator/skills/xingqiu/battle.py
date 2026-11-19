"""行秋的时间相关特例：剑雨触发与限频、每波柄数对应的命中帧、雨帘剑治疗与到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_started
from gi_simulator.models.constellations import constellation_level
from .definition import WAVE_GATE_FRAMES, WAVE_HIT_FRAME
from .mechanics import EXPIRY_KEYS, expire_in_place, wave_size


def _cons(ctx):
    return constellation_level(ctx.member.character, ctx.member.constellation)


def adjust_timing(ctx, key, previous, timing, origins):
    if key == 'sword_rain' and ctx.state is not None:
        # 一波剑雨的所有剑同帧命中；柄数随波次变化。
        timing.hit_frames = [WAVE_HIT_FRAME] * wave_size(ctx.state, _cons(ctx))


def prepare_inputs(ctx, execution):
    """当前场上角色开始普通攻击时召唤剑雨，每 60 帧至多一次（与 gcsim 的状态监听一致）。"""
    if (not ctx.state or not ctx.state.stance_active or not normal_attack_started(ctx, execution)
            or not ctx.ready('sword_rain')):
        return
    ctx.gate('sword_rain', WAVE_GATE_FRAMES)
    ctx.schedule(ctx.frame, lambda: ctx.state.stance_active and ctx.start_action('sword_rain'))


def heal(ctx, count):
    for _ in range(count):
        ctx.schedule(ctx.frame, lambda: ctx.state.pending_heals and ctx.start_action('rain_sword_heal'))


def state_event(ctx, event):
    if event.key == 'xingqiu.rain_heal' and event.operation == 'activate':
        heal(ctx, int(event.amount or 1))
        return True
    return False


def expire_state(ctx, key, target):
    name = key.removeprefix('xingqiu.')
    if not key.startswith('xingqiu.') or name not in EXPIRY_KEYS:
        return False
    heal(ctx, expire_in_place(ctx.world, name))
    return True


def battle_adapter():
    return BattleAdapter(normal_count=5, adjust_timing=adjust_timing, prepare_inputs=prepare_inputs,
                         state_event=state_event, expire_state=expire_state)
