"""螭骨剑：战斗开始起每 4 秒检查一次在场叠层，以及 1 秒受击减层限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import LOSS_ICD_KEY, MAX_STACKS, SOURCE, STACK_INTERVAL_SECONDS
from .mechanics import expire_in_place

INTERVAL_FRAMES = STACK_INTERVAL_SECONDS * 60


def initialize(ctx, has_user_state):
    def tick():
        if ctx.active_id == ctx.owner:
            state = ctx.equipment_state()
            if state.stacks < MAX_STACKS:
                state.stacks += 1
                explain(SOURCE, 'stack', owner_id=ctx.owner, stacks=state.stacks)
        ctx.schedule(ctx.frame + INTERVAL_FRAMES, tick)

    ctx.schedule(ctx.frame + INTERVAL_FRAMES, tick)


def expire_state(ctx, key, target):
    if key != LOSS_ICD_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(initialize=initialize, expire_state=expire_state)
