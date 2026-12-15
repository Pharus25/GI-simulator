"""落霞：7 秒状态转换冷却到期（与 gcsim Expiry() < f 一致，第 420 帧仍在冷却，第 421 帧就绪）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_FRAMES, ICD_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key != ICD_KEY:
        return False
    version = ctx.version(ICD_KEY)

    def expire():
        if not ctx.current(ICD_KEY, version):
            return
        expire_in_place(ctx.equipment_state(), ICD_KEY)
        ctx.log('state_expire', key=ICD_KEY)

    ctx.schedule(ctx.frame + ICD_FRAMES + 1, expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
