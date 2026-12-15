"""匣里日月：两个独立 6 秒（360 帧）增益到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, NORMAL_BUFF_KEY, SKILL_BURST_BUFF_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key not in (SKILL_BURST_BUFF_KEY, NORMAL_BUFF_KEY):
        return False
    key = event.key
    version = ctx.version(key)

    def on_expire(ver=version, k=key):
        if not ctx.current(k, ver):
            return
        expire_in_place(ctx.equipment_state(), k)
        ctx.log('state_expire', key=k)

    # gcsim Expiry() < f：第 360 帧仍生效，第 361 帧失效。
    ctx.schedule(ctx.frame + BUFF_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
