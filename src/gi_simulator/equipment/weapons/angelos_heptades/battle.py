"""尘光七谕：每 0.5 秒刷新先导之光增伤及 20 秒 / 14 秒按帧到期。"""
import math
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ENERGY_ICD_KEY, LIGHT_KEY, REFRESH_INTERVAL
from .mechanics import compute_light_bonus, expire_in_place

REFRESH_FRAMES = math.ceil(REFRESH_INTERVAL * 60)


def battle_adapter():
    refresh_src = 0

    def _refresh_loop(ctx, src):
        if refresh_src != src:
            return
        state = ctx.equipment_state()
        if not state.light_active:
            return
        state.cached_bonus = compute_light_bonus(ctx.world, ctx.index, ctx.member.weapon)
        ctx.schedule(ctx.frame + REFRESH_FRAMES, lambda s=src: _refresh_loop(ctx, s))

    def state_event(ctx, event):
        nonlocal refresh_src
        if event.key == LIGHT_KEY and event.operation == 'refresh':
            refresh_src += 1
            src = refresh_src
            ctx.schedule(ctx.frame + REFRESH_FRAMES, lambda s=src: _refresh_loop(ctx, s))
            return False
        return False

    def expire_state(ctx, window_key, target):
        if window_key not in (LIGHT_KEY, ENERGY_ICD_KEY):
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(state_event=state_event, expire_state=expire_state)
