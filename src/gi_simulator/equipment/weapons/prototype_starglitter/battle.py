"""试作星镰：12 秒状态到期调度（与 gcsim Expiry() < f 一致，第 720 帧仍有效，第 721 帧清零）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import DURATION_FRAMES, WINDOW_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key != WINDOW_KEY:
        return False
    version = ctx.version(WINDOW_KEY)

    def expire():
        if not ctx.current(WINDOW_KEY, version):
            return
        expire_in_place(ctx.equipment_state(), WINDOW_KEY)
        ctx.log('state_expire', key=WINDOW_KEY)

    ctx.schedule(ctx.frame + DURATION_FRAMES + 1, expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
