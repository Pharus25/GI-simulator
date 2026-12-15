"""寸心余响：12 秒（720 帧）元素精通与星烁反应伤害加成窗口到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, EM_KEY, STELLAR_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key not in (EM_KEY, STELLAR_KEY):
        return False
    key = event.key
    if event.operation == 'clear':
        ctx.version(key)
        return True
    version = ctx.version(key)

    def on_expire(ver=version, target_key=key):
        if not ctx.current(target_key, ver):
            return
        expire_in_place(ctx.equipment_state(), target_key)
        ctx.log('state_expire', key=target_key)

    # gcsim Expiry() < f：第 720 帧仍生效，第 721 帧失效。
    ctx.schedule(ctx.frame + BUFF_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
