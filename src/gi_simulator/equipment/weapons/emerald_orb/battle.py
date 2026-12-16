"""翡玉法球：12 秒（720 帧）攻击力加成到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, BUFF_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key != BUFF_KEY:
        return False
    version = ctx.version(BUFF_KEY)

    def on_expire(ver=version):
        if not ctx.current(BUFF_KEY, ver):
            return
        expire_in_place(ctx.equipment_state(), BUFF_KEY)
        ctx.log('state_expire', key=BUFF_KEY)

    # gcsim Expiry() < f：第 720 帧仍生效，第 721 帧失效（不模拟卡肉延长）。
    ctx.schedule(ctx.frame + BUFF_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
