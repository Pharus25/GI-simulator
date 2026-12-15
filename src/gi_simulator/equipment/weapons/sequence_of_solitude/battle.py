"""冷寂迸音：15 秒冷却到期与 1 帧延迟物理范围伤害调度（触发时锁生命值上限）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import (
    COOLDOWN_FRAMES,
    ICD_KEY,
    PROC_DELAY_FRAMES,
    PROC_EVENT_KEY,
)
from .mechanics import expire_in_place, solitude_proc_damage


def state_event(ctx, event):
    if event.key == PROC_EVENT_KEY:
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        damage = solitude_proc_damage(ctx.member.weapon)
        ctx.schedule(
            ctx.frame + PROC_DELAY_FRAMES,
            lambda dmg=damage, snap=snapshot: ctx.start_action(dmg, snapshot=snap),
        )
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

        # gcsim Expiry() < f：第 900 帧仍在冷却，第 901 帧就绪。
        ctx.schedule(ctx.frame + COOLDOWN_FRAMES + 1, on_icd_end, priority=0)
        return True

    return False


def battle_adapter():
    return BattleAdapter(state_event=state_event)
