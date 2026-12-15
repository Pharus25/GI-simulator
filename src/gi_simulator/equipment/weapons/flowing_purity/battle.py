"""纯水流华：10 秒（600 帧）内置冷却到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_FRAMES, ICD_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key != ICD_KEY:
        return False
    version = ctx.version(ICD_KEY)

    def on_expire(ver=version):
        if not ctx.current(ICD_KEY, ver):
            return
        expire_in_place(ctx.equipment_state(), ICD_KEY)
        ctx.log('state_expire', key=ICD_KEY)

    # gcsim Expiry() < f：第 600 帧仍在冷却，第 601 帧就绪。
    ctx.schedule(ctx.frame + ICD_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
