"""溢彩心念：坠地命中 0.1 秒后只删除未被刷新过的状态。"""
import math
from gi_simulator.battle.hooks import BattleAdapter
from .definition import CLEAR_KEY, PLUNGE_KEY, SKILL_BURST_KEY
from .mechanics import expire_in_place


def battle_adapter():
    expiry = {PLUNGE_KEY: -1, SKILL_BURST_KEY: -1}

    def _clear_unmodified(ctx, plunge_f, sb_f):
        state = ctx.equipment_state()
        if state.plunge_active and expiry[PLUNGE_KEY] == plunge_f:
            state.plunge_active = False
            expiry[PLUNGE_KEY] = -1
        if state.skill_burst_active and expiry[SKILL_BURST_KEY] == sb_f:
            state.skill_burst_active = False
            expiry[SKILL_BURST_KEY] = -1

    def state_event(ctx, event):
        if event.key in (PLUNGE_KEY, SKILL_BURST_KEY) and event.operation == 'refresh':
            expiry[event.key] = ctx.frame + math.ceil(event.duration * 60)
            return False
        if event.key == CLEAR_KEY and event.operation == 'refresh':
            plunge_f = expiry[PLUNGE_KEY]
            sb_f = expiry[SKILL_BURST_KEY]
            ctx.schedule(
                ctx.frame + math.ceil(event.duration * 60),
                lambda pf=plunge_f, sf=sb_f: _clear_unmodified(ctx, pf, sf),
            )
            return True
        return False

    def expire_state(ctx, window_key, target):
        if window_key not in (PLUNGE_KEY, SKILL_BURST_KEY):
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        expiry[window_key] = -1
        return True

    return BattleAdapter(state_event=state_event, expire_state=expire_state)
