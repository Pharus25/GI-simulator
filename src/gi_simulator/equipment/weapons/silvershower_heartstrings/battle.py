"""白雨心弦：各层独立到期与掉层后 4 秒爆发暴击保留。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import (
    BOND_KEY,
    BURST_CR_LINGER_KEY,
    HEALING_KEY,
    LINGER_DURATION,
    SKILL_KEY,
)
from .mechanics import expire_in_place

LINGER_FRAMES = LINGER_DURATION * 60
_STACK_KEYS = (SKILL_KEY, BOND_KEY, HEALING_KEY)


def battle_adapter():
    linger_src = None

    def _expire_linger(ctx, src):
        if linger_src != src:
            return
        expire_in_place(ctx.equipment_state(), BURST_CR_LINGER_KEY)

    def expire_state(ctx, window_key, target):
        nonlocal linger_src
        if window_key == BURST_CR_LINGER_KEY:
            expire_in_place(ctx.equipment_state(), BURST_CR_LINGER_KEY)
            return True
        if window_key not in _STACK_KEYS:
            return False
        if expire_in_place(ctx.equipment_state(), window_key):
            src = ctx.frame
            linger_src = src
            ctx.schedule(ctx.frame + LINGER_FRAMES, lambda: _expire_linger(ctx, src))
        return True

    return BattleAdapter(expire_state=expire_state)
