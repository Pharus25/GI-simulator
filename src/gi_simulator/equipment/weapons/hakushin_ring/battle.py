"""白辰之环：1 秒（60 帧）按元素内置冷却到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_FRAMES, ICD_KEY_PREFIX
from .mechanics import expire_in_place


def state_event(ctx, event):
    if not event.key.startswith(ICD_KEY_PREFIX):
        return False
    ele_name = event.key[len(ICD_KEY_PREFIX):]
    version = ctx.version(event.key)

    def on_expire(ver=version, name=ele_name, key=event.key):
        if not ctx.current(key, ver):
            return
        expire_in_place(ctx.equipment_state(), name)
        ctx.log('state_expire', key=key)

    # gcsim Expiry() < f：第 60 帧仍在冷却，第 61 帧就绪。
    ctx.schedule(ctx.frame + ICD_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
