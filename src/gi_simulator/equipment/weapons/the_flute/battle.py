"""笛剑：和音触发的延迟伤害与层数/限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import PROC_DELAY_FRAMES
from .mechanics import STACK_KEY, ICD_KEY, PROC_KEY, harmonic_damage, expire_in_place


def state_event(ctx, event):
    if event.key == PROC_KEY and event.operation == 'activate':
        damage = harmonic_damage(ctx.member.weapon)
        ctx.schedule(ctx.frame + PROC_DELAY_FRAMES, lambda: ctx.start_action(damage))
        return True
    return False


def expire_state(ctx, key, target):
    if key not in (STACK_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
