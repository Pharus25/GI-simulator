"""四风原典：战斗开始起每 4 秒（240 帧）检查装备者是否在场并叠层（gcsim 同）。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from .definition import MAX_STACKS, SOURCE, STACK_INTERVAL_SECONDS

INTERVAL_FRAMES = STACK_INTERVAL_SECONDS * 60


def initialize(ctx, has_user_state):
    def tick():
        if ctx.active_id == ctx.owner:
            state = ctx.equipment_state()
            if state.stacks < MAX_STACKS:
                state.stacks += 1
                explain(SOURCE, 'battle', owner_id=ctx.owner, stacks=state.stacks)
        ctx.schedule(ctx.frame + INTERVAL_FRAMES, tick)

    ctx.schedule(ctx.frame + INTERVAL_FRAMES, tick)


def battle_adapter():
    return BattleAdapter(initialize=initialize)
