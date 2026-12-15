"""盈满之实：0.3 秒间隔（18 帧，到期帧仍生效）与每 6 秒（360 帧）逐层消退。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_FRAMES, ICD_KEY, STACK_LOSS_FRAMES, STACK_LOSS_KEY
from .mechanics import expire_in_place


def state_event(ctx, event):
    if event.key == ICD_KEY:
        version = ctx.version(ICD_KEY)

        def on_icd_end(ver=version):
            if not ctx.current(ICD_KEY, ver):
                return
            expire_in_place(ctx.equipment_state(), ICD_KEY)
            ctx.log('state_expire', key=ICD_KEY)

        # gcsim Expiry() < f：第 18 帧仍在间隔内，第 19 帧可再次叠层。
        ctx.schedule(ctx.frame + ICD_FRAMES + 1, on_icd_end, priority=0)
        return True

    if event.key == STACK_LOSS_KEY:
        version = ctx.version(STACK_LOSS_KEY)

        def on_stack_loss(ver=version):
            if not ctx.current(STACK_LOSS_KEY, ver):
                return
            state = ctx.equipment_state()
            if state.stacks <= 0:
                return
            expire_in_place(state, STACK_LOSS_KEY)
            ctx.log('state_expire', key=STACK_LOSS_KEY, stacks=state.stacks)
            if state.stacks > 0:
                ctx.schedule(ctx.frame + STACK_LOSS_FRAMES, on_stack_loss, priority=0)

        ctx.schedule(ctx.frame + STACK_LOSS_FRAMES, on_stack_loss, priority=0)
        return True

    return False


def battle_adapter():
    return BattleAdapter(state_event=state_event)
