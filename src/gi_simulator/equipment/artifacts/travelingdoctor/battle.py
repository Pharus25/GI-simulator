"""游医：装备者施放元素爆发时（动作开始帧）恢复自身生命值。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from ...explanation import explain
from .definition import SOURCE
from .mechanics import NAME, burst_heal_effects


def sample_cast(ctx, execution):
    key = getattr(execution.action, 'key', '')
    if execution.actor != ctx.owner or execution.background or not key.startswith('burst'):
        return
    explain(SOURCE, 'burst_heal', owner_id=ctx.owner)
    ctx.run_effects(burst_heal_effects(), NAME, snapshot=capture_stat_snapshot(ctx.world, ctx.index))


def battle_adapter():
    return BattleAdapter(sample_cast=sample_cast)
