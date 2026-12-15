"""罗网勾针：12 秒元素精通窗口到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, EM_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key != EM_KEY:
        return False
    if event.operation == 'clear':
        ctx.version(EM_KEY)
        return True
    version = ctx.version(EM_KEY)

    def on_expire(ver=version):
        if not ctx.current(EM_KEY, ver):
            return
        expire_in_place(ctx.equipment_state(), EM_KEY)
        ctx.log('state_expire', key=EM_KEY)

    # gcsim Expiry() < f：第 720 帧仍生效，第 721 帧失效。
    ctx.schedule(ctx.frame + BUFF_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
