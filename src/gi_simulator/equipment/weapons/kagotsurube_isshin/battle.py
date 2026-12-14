"""笼钓瓶一心：触发帧快照（含刚获得的 15% 攻击力加成）、1 帧后伤害与 8 秒到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from .definition import BUFF_KEY, ICD_KEY, PROC_DELAY_FRAMES, PROC_KEY
from .mechanics import expire_in_place, hewing_gale_damage


def state_event(ctx, event):
    if event.key == PROC_KEY and event.operation == 'activate':
        damage = hewing_gale_damage(ctx.member.weapon)
        # gcsim QueueAttack(ai, ..., 0, 1)：在触发帧（第 0 帧）锁定面板（包含刚获得的 15% 攻击力加成），1 帧后命中。
        snapshot = capture_stat_snapshot(ctx.world, ctx.index)
        ctx.schedule(ctx.frame + PROC_DELAY_FRAMES, lambda snap=snapshot: ctx.start_action(damage, snapshot=snap))
        return True
    return False


def expire_state(ctx, key, target):
    if key not in (BUFF_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
