"""飞天大御剑：6 秒层数持续与 0.5 秒限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import DURATION_FRAMES, ICD_FRAMES, ICD_KEY, STACKS_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key == STACKS_KEY:
        if event.operation == 'clear':
            ctx.version(STACKS_KEY)
            return True
        version = ctx.version(STACKS_KEY)

        def on_stacks_end(ver=version):
            if not ctx.current(STACKS_KEY, ver):
                return
            expire_in_place(ctx.equipment_state(), STACKS_KEY)
            ctx.log('state_expire', key=STACKS_KEY)

        # gcsim Expiry() < f：第 360 帧仍有效，第 361 帧失效（不模拟卡肉延长）。
        ctx.schedule(ctx.frame + DURATION_FRAMES + 1, on_stacks_end, priority=0)
        return True

    if event.key == ICD_KEY:
        if event.operation == 'clear':
            ctx.version(ICD_KEY)
            return True
        version = ctx.version(ICD_KEY)

        def on_icd_end(ver=version):
            if not ctx.current(ICD_KEY, ver):
                return
            expire_in_place(ctx.equipment_state(), ICD_KEY)
            ctx.log('state_expire', key=ICD_KEY)

        # gcsim Expiry() < f：第 30 帧仍在限频，第 31 帧就绪（不模拟卡肉延长）。
        ctx.schedule(ctx.frame + ICD_FRAMES + 1, on_icd_end, priority=0)
        return True

    return False


def battle_adapter():
    return BattleAdapter(state_event=state_event)
