"""鹮穿之喙：6 秒叠层与 0.5 秒间隔到期（gcsim Expiry() < f 口径）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, ICD_FRAMES, ICD_KEY, STACKS_KEY
from .mechanics import expire_in_place

_WINDOW_FRAMES = {
    STACKS_KEY: BUFF_FRAMES,
    ICD_KEY: ICD_FRAMES,
}


def state_event(ctx, event):
    frames = _WINDOW_FRAMES.get(event.key)
    if frames is None:
        return False
    version = ctx.version(event.key)

    def expire(key=event.key, ver=version):
        if not ctx.current(key, ver):
            return
        expire_in_place(ctx.equipment_state(), key)
        ctx.log('state_expire', key=key)

    ctx.schedule(ctx.frame + frames + 1, expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
