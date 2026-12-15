"""王下近侍：720 帧到期触发伤害（或退场提前触发）、20 秒冷却到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from ...explanation import explain
from .definition import (
    BUFF_FRAMES,
    BUFF_WINDOW_KEY,
    ICD_FRAMES,
    ICD_KEY,
    PROC_DELAY_FRAMES,
    PROC_EVENT_KEY,
    SOURCE,
)
from .mechanics import expire_in_place, teach_proc_damage


def _schedule_proc(ctx):
    snapshot = capture_stat_snapshot(ctx.world, ctx.index)
    damage = teach_proc_damage(ctx.member.weapon)
    ctx.schedule(
        ctx.frame + PROC_DELAY_FRAMES,
        lambda dmg=damage, snap=snapshot: ctx.start_action(dmg, snapshot=snap),
    )


def state_event(ctx, event):
    if event.key == PROC_EVENT_KEY:
        _schedule_proc(ctx)
        return True

    if event.key == BUFF_WINDOW_KEY:
        if event.operation == 'clear':
            ctx.version(BUFF_WINDOW_KEY)
            return True
        version = ctx.version(BUFF_WINDOW_KEY)

        def on_teachings_end(ver=version):
            if not ctx.current(BUFF_WINDOW_KEY, ver):
                return
            state = ctx.equipment_state()
            if not state.active:
                return
            # gcsim QueueCharTask(triggerAttack, 720)：第 720 帧仍在生效，先移除增益再队列 1 帧后伤害。
            expire_in_place(state, BUFF_WINDOW_KEY)
            ctx.log('state_expire', key=BUFF_WINDOW_KEY)
            explain(SOURCE, 'proc', owner_id=ctx.owner, reason='expiry')
            _schedule_proc(ctx)

        ctx.schedule(ctx.frame + BUFF_FRAMES, on_teachings_end, priority=0)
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

        # gcsim Expiry() < f：第 1200 帧仍在冷却，第 1201 帧就绪。
        ctx.schedule(ctx.frame + ICD_FRAMES + 1, on_icd_end, priority=0)
        return True

    return False


def battle_adapter():
    return BattleAdapter(state_event=state_event)
