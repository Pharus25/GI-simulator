"""赤沙之杖：10 秒层数到期与 0.3 秒 3 次滑动窗口计数。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY, ICD_SECONDS, STACKS_KEY
from .mechanics import expire_in_place


def battle_adapter():
    icd_frames = round(ICD_SECONDS * 60)

    def state_event(ctx, event):
        if event.key == ICD_KEY and event.operation == 'activate':
            ctx.schedule(ctx.frame + icd_frames, lambda: expire_in_place(ctx.equipment_state(), ICD_KEY))
            return True
        return False

    def expire_state(ctx, window_key, target):
        if window_key != STACKS_KEY:
            return False
        expire_in_place(ctx.equipment_state(), window_key)
        return True

    return BattleAdapter(state_event=state_event, expire_state=expire_state)
