"""乘浪的回旋：10 秒生命值加成与 15 秒冷却到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, BUFF_KEY, COOLDOWN_FRAMES, ICD_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key not in (BUFF_KEY, ICD_KEY):
        return False
    version = ctx.version(event.key)
    delay = BUFF_FRAMES if event.key == BUFF_KEY else COOLDOWN_FRAMES

    def on_expire(key=event.key, ver=version):
        if not ctx.current(key, ver):
            return
        expire_in_place(ctx.equipment_state(), key)
        ctx.log('state_expire', key=key)

    # gcsim Expiry() < f：第 600 / 900 帧仍生效，第 601 / 901 帧失效。
    ctx.schedule(ctx.frame + delay + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
