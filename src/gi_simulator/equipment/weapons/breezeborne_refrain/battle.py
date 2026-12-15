"""柔风游弦：2 帧叠层间隔与 720 帧「蛇信的死毒」到期（按 gcsim 到期帧仍生效）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_FRAMES, ICD_KEY, VIPER_FRAMES, VIPER_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key not in (ICD_KEY, VIPER_KEY):
        return False
    version = ctx.version(event.key)
    frames = ICD_FRAMES if event.key == ICD_KEY else VIPER_FRAMES

    def on_expire(ver=version, key=event.key):
        if not ctx.current(key, ver):
            return
        expire_in_place(ctx.equipment_state(), key)
        ctx.log('state_expire', key=key)

    # gcsim Expiry() < f：到期帧仍生效，下一帧才失效。
    ctx.schedule(ctx.frame + frames + 1, on_expire, priority=0)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event)
