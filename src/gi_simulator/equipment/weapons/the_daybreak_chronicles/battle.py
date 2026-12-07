"""黎明破晓之史：开场启动三组每秒衰减、命中刷新衰减起点及 0.1 秒同类间隔恢复。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (
    BURST_DECAY_KEY,
    BURST_ICD_KEY,
    DECAY_INTERVAL,
    NORMAL_DECAY_KEY,
    NORMAL_ICD_KEY,
    SKILL_DECAY_KEY,
    SKILL_ICD_KEY,
)
from .mechanics import expire_in_place

DECAY_FRAMES = DECAY_INTERVAL * 60
_DECAY_KEYS = {
    NORMAL_DECAY_KEY: 'normal',
    SKILL_DECAY_KEY: 'skill',
    BURST_DECAY_KEY: 'burst',
}
_STACK_FIELDS = {
    'normal': 'normal_stacks',
    'skill': 'skill_stacks',
    'burst': 'burst_stacks',
}
_ICD_KEYS = (NORMAL_ICD_KEY, SKILL_ICD_KEY, BURST_ICD_KEY)


def battle_adapter():
    decay_src = {'normal': 0, 'skill': 0, 'burst': 0}

    def _decrease_stacks(ctx, kind, src):
        if decay_src[kind] != src:
            return
        state = ctx.equipment_state()
        field = _STACK_FIELDS[kind]
        cur = getattr(state, field)
        if cur <= 0:
            return
        setattr(state, field, cur - 1)
        if cur - 1 > 0:
            ctx.schedule(ctx.frame + DECAY_FRAMES, lambda: _decrease_stacks(ctx, kind, src))

    def initialize(ctx, supplied):
        for kind in ('normal', 'skill', 'burst'):
            decay_src[kind] = ctx.frame
            ctx.schedule(ctx.frame + DECAY_FRAMES, lambda k=kind, s=ctx.frame: _decrease_stacks(ctx, k, s))

    def state_event(ctx, event):
        kind = _DECAY_KEYS.get(event.key)
        if kind is None or event.operation != 'refresh':
            return False
        src = ctx.frame
        decay_src[kind] = src
        ctx.schedule(ctx.frame + DECAY_FRAMES, lambda k=kind, s=src: _decrease_stacks(ctx, k, s))
        return True

    def expire_state(ctx, window_key, target):
        if window_key not in _ICD_KEYS:
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(initialize=initialize, state_event=state_event, expire_state=expire_state)
