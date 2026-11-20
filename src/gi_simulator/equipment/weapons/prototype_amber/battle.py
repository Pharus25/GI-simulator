"""装备者在场施放元素爆发后，第 2、4、6 秒各结算一次回能与全队治疗（gcsim 同）。"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import INTERVAL, TICKS
from .mechanics import tick_effects


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    if execution.actor != ctx.owner or execution.background or not key.startswith('burst'):
        return
    if ctx.active_id != ctx.owner:
        return
    for n in range(1, TICKS + 1):
        ctx.schedule(execution.start + n * INTERVAL * 60,
                     lambda: ctx.run_effects(tick_effects(ctx.world, ctx.owner), '试作金珀'))


def battle_adapter():
    return BattleAdapter(sample_cast=sample_cast)
