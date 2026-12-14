"""水仙十字之剑：6 帧后快照并造成物理伤害（切人后仍发生）与 12 秒限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY, PROC_DELAY_FRAMES, PROC_KEY
from .mechanics import energy_blast_damage, expire_in_place


def state_event(ctx, event):
    if event.key == PROC_KEY and event.operation == 'activate':
        damage = energy_blast_damage(ctx.member.weapon)
        # gcsim：先延迟 6 帧再 QueueAttack(0, 0)，在第 6 帧快照并命中；QueueCharTask 切人后仍会执行。
        ctx.schedule(ctx.frame + PROC_DELAY_FRAMES, lambda: ctx.start_action(damage))
        return True
    return False


def expire_state(ctx, key, target):
    if key != ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
