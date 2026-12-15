"""船坞长剑与同效果武器：标记/限频到期与 2 秒后延迟回能。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ENERGY_DELAY_FRAMES, WEAPON_SPECS
from .mechanics import ICD_KEY, REFUND_KEY, SYMBOL_KEY, expire_in_place, refund_effects


def state_event(ctx, event):
    if event.key == REFUND_KEY and event.operation == 'activate':
        consumed = ctx.equipment_state().last_consumed
        if consumed > 0:
            key = ctx.extension.split(':', 1)[1]
            passive_name = WEAPON_SPECS[key]['passive_name']
            ctx.schedule(
                ctx.frame + ENERGY_DELAY_FRAMES,
                lambda c=consumed, name=passive_name: ctx.run_effects(
                    refund_effects(ctx.world, ctx.owner, c), name
                ),
            )
        return True
    return False


def expire_state(ctx, key, target):
    if key not in (SYMBOL_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
