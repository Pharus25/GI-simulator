"""霜辰：重击与元素战技 10 秒（600 帧）元素精通增益到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import BUFF_FRAMES, CA_KEY, SKILL_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key not in (CA_KEY, SKILL_KEY):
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

    # gcsim Expiry() < f：第 600 帧仍生效，第 601 帧失效。
    ctx.schedule(ctx.frame + BUFF_FRAMES + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
