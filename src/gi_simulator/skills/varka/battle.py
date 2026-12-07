"""法尔伽的时间相关特例：普攻与重击前摇、狂飙突进各段的附着计数、四风将起的恢复计时、模式延长与到期。"""
import math

from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.models.battle import AttachmentConfig
from .definition import NORMAL_WINDUP, CHARGED_WINDUP, C2_DELAY_FRAMES, FOUR_WINDS_CHARGES
from .mechanics import (STORM_ATTACKS, EXPIRY_KEYS, advance_in_place, cons_of, expire_in_place, leave_field,
                        resolve_key)

# gcsim：狂飙突进的普攻、重击（含苍噬）转化元素与风元素各自独立计数；二命额外攻击不附着元素。
STORM_ICD = {('normal', 'elem'): AttachmentConfig(icd_group='varka.normal_elem'),
             ('normal', 'wind'): AttachmentConfig(icd_group='varka.normal_wind'),
             ('charged', 'elem'): AttachmentConfig(icd_group='varka.charged_elem'),
             ('charged', 'wind'): AttachmentConfig(icd_group='varka.charged_wind')}
C2_HIT = AttachmentConfig(aura_units=0)


def _shift(timing, frames):
    timing.hit_frames = [f + frames for f in timing.hit_frames]
    timing.duration_frames += frames
    timing.transition_frames = {k: v + frames for k, v in timing.transition_frames.items()}


def adjust_timing(ctx, key, previous, timing, origins):
    state = ctx.state
    if state is None:
        return
    # 苍噬在 gcsim 中是重击状态（ChargeAttackState），四风将起是战技状态：之后的普攻没有前摇，苍噬之后的重击也没有。
    if key.startswith('normal_attack_') and previous not in ('normal', 'charged', 'azure_devour', 'skill', 'four_winds', 'burst'):
        _shift(timing, NORMAL_WINDUP)
    if key in ('charged_attack', 'azure_devour') and previous not in ('normal', 'charged', 'azure_devour'):
        _shift(timing, CHARGED_WINDUP)
    if state.mode and key in STORM_ATTACKS:
        kind = 'charged' if key == 'charged_attack' else 'normal'
        timing.hit_applications = {i: STORM_ICD[kind, name.rsplit('_', 1)[1]]
                                   for i, name in enumerate(STORM_ATTACKS[key])}
    if key == 'azure_devour':
        timing.hit_applications = {i: STORM_ICD['charged', 'elem' if i % 2 == 0 else 'wind'] for i in range(4)}
    if key in ('four_winds', 'azure_devour') and cons_of(ctx.member) >= 2:
        timing.hit_frames = [float(C2_DELAY_FRAMES), *timing.hit_frames]
        timing.hit_applications = {0: C2_HIT, **{i + 1: v for i, v in timing.hit_applications.items()}}


def battle_adapter():
    # 每场战斗一个实例：只保留一条四风将起的恢复计时。
    clock = {'synced': 0}

    def sync(ctx):
        state = ctx.state
        if state is None:
            return
        advance_in_place(state, (ctx.frame - clock['synced']) / 60)
        clock['synced'] = ctx.frame
        version = ctx.version('recharge')
        if state.charges < FOUR_WINDS_CHARGES:
            # 至少 1 帧：剩余时间不足 1 帧的恢复在下一帧完成，避免同帧反复调度。
            ctx.schedule(ctx.frame + max(1, math.ceil(state.recovery * 60 - 1e-9)),
                         lambda: ctx.current('recharge', version) and sync(ctx))

    def hook(ctx, execution):
        sync(ctx)

    def state_event(ctx, event):
        # 狂飙突进：进入时计时 12 秒，元素爆发以 amount 延长剩余时间，退场或清除时取消。
        if event.key != 'varka.mode':
            return False
        if event.operation == 'clear':
            ctx.version('mode')
            return True
        if event.operation == 'activate':
            clock['mode_end'] = ctx.frame + math.ceil(event.duration * 60)
        elif event.amount and clock.get('mode_end', -1) > ctx.frame:
            clock['mode_end'] += math.ceil(event.amount * 60)
        else:
            return True
        version = ctx.version('mode')

        def expire():
            if ctx.current('mode', version):
                expire_in_place(ctx.world, 'mode')
        ctx.schedule(clock['mode_end'], expire)
        return True

    def expire_state(ctx, key, target):
        name = key.removeprefix('varka.')
        if not key.startswith('varka.') or name not in EXPIRY_KEYS:
            return False
        expire_in_place(ctx.world, name, target)
        return True

    def before_switch(ctx):
        if leave_field(ctx.world):
            ctx.version('mode')

    return BattleAdapter(normal_count=5, resolve_action=resolve_key, adjust_timing=adjust_timing,
                         prepare_inputs=hook, after_hit=hook, finish=hook, state_event=state_event,
                         expire_state=expire_state, before_switch=before_switch,
                         talent_categories={'four_winds': 'skill', 'azure_devour': 'skill'})
