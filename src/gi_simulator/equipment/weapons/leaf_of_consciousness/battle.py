"""种识之叶：按帧战斗延迟 60 帧由当前场上角色拾取，以及 20 秒限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import LEAF_NAME, LEAF_PICKUP_FRAMES
from .mechanics import ICD_KEY, PICKUP_KEY, expire_in_place, pickup_effects


def initialize(ctx, supplied):
    from gi_simulator.equipment.models import EquipmentState
    ctx.world.equipment_states.setdefault(ctx.owner, EquipmentState()).effect(ctx.extension).delayed_pickup = True


def state_event(ctx, event):
    if event.key == PICKUP_KEY and event.operation == 'activate':
        ctx.schedule(
            ctx.frame + LEAF_PICKUP_FRAMES,
            lambda: ctx.run_effects(pickup_effects(ctx.world, ctx.owner), LEAF_NAME),
        )
        return True
    return False


def expire_state(ctx, key, target):
    if key != ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(initialize=initialize, state_event=state_event, expire_state=expire_state)
