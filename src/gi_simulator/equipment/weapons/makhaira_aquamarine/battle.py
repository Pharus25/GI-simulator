"""玛海菈的水色：战斗开始时（第 0 帧）立即生效，此后每 10 秒触发一次。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import INTERVAL_FRAMES, PASSIVE_NAME
from .mechanics import apply_aquamarine_effects


def initialize(ctx, has_user_state):
    def tick():
        ctx.run_effects(apply_aquamarine_effects(ctx.world, ctx.owner), PASSIVE_NAME)
        ctx.schedule(ctx.frame + INTERVAL_FRAMES, tick, priority=0)

    ctx.schedule(ctx.frame, tick, priority=0)


def battle_adapter():
    return BattleAdapter(initialize=initialize)
