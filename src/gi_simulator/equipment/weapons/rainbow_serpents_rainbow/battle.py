"""虹蛇的雨弦：8 秒攻击力窗口到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ATK_KEY, BUFF_FRAMES
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key != ATK_KEY:
        return False
    if event.operation == 'clear':
        ctx.version(ATK_KEY)
        return True
    version = ctx.version(ATK_KEY)

    def on_expire(ver=version):
        if not ctx.current(ATK_KEY, ver):
            return
        expire_in_place(ctx.equipment_state(), ATK_KEY)
        ctx.log('state_expire', key=ATK_KEY)

    # gcsim Expiry() < f：第 480 帧仍生效，第 481 帧失效。
    ctx.schedule(ctx.frame + BUFF_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
