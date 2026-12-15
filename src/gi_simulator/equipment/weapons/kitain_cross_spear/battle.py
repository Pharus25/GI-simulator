"""喜多院十文字：命中后第 2、4、6 秒延迟回能与 10 秒限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ICD_KEY, PASSIVE_NAME, REGEN_COUNT, REGEN_INTERVAL_SECONDS, REGEN_KEY
from .mechanics import expire_in_place, regen_effects

REGEN_INTERVAL_FRAMES = REGEN_INTERVAL_SECONDS * 60


def state_event(ctx, event):
    if event.key == REGEN_KEY and event.operation == 'activate':
        for step in range(1, REGEN_COUNT + 1):
            ctx.schedule(
                ctx.frame + step * REGEN_INTERVAL_FRAMES,
                lambda: ctx.run_effects(regen_effects(ctx.world, ctx.owner), PASSIVE_NAME),
            )
        return True
    return False


def expire_state(ctx, key, target):
    if key != ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(state_event=state_event, expire_state=expire_state)
