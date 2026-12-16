"""弹弓：按帧战斗中记录「命中帧 − 发射（锁面板）帧」的飞行时间。"""
from gi_simulator.battle.hooks import BattleAdapter
from .models import SlingshotInputs


def prepare_hit(ctx, execution, hit):
    if execution.actor != ctx.owner:
        return
    if not any(d.damage_type in ('normal', 'charged') for d in execution.effects.damages):
        return
    index = len(execution.effects.damages) - execution.remaining
    timing = execution.timing
    snap_offset = timing.hit_snapshot_frames.get(index, timing.snapshot_frame)
    travel = 0 if snap_offset is None else max(0, ctx.frame - (execution.start + snap_offset))
    hit.equipment_inputs.setdefault(ctx.owner, {})[ctx.extension] = SlingshotInputs(travel_frames=travel)


def battle_adapter():
    return BattleAdapter(prepare_hit=prepare_hit)
