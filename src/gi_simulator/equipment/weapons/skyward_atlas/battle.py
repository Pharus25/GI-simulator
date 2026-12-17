"""天空之卷：普通攻击命中概率触发高天流云（6 次锁面板物理伤害）与 30 秒冷却。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from ...explanation import explain
from .definition import (
    CLOUD_INTERVAL_FRAMES,
    CLOUD_TICKS,
    CLOUD_TRAVEL_FRAMES,
    COOLDOWN_SECONDS,
    ICD_KEY,
    PROC_CHANCE,
    SOURCE,
)
from .mechanics import cloud_proc_damage


def resolved(ctx, execution, skill):
    """装备者在场时普通攻击命中：50% 概率触发，冷却 30 秒，15 秒内共 6 次物理伤害（gcsim 同）。"""
    if ctx.active_id != ctx.owner:
        return
    if skill.damage_type != 'normal':
        return
    if not ctx.ready(ICD_KEY):
        return
    if ctx.random() > PROC_CHANCE:
        return
    ctx.gate(ICD_KEY, COOLDOWN_SECONDS * 60, inclusive=True)
    snapshot = capture_stat_snapshot(ctx.world, ctx.index)
    damage = cloud_proc_damage(ctx.member.weapon)
    explain(SOURCE, 'cloud', owner_id=ctx.owner, multiplier=damage.multiplier)
    for i in range(1, CLOUD_TICKS + 1):
        ctx.schedule(
            ctx.frame + i * CLOUD_INTERVAL_FRAMES + CLOUD_TRAVEL_FRAMES,
            lambda: ctx.start_action(damage, snapshot=snapshot),
        )


def battle_adapter():
    return BattleAdapter(resolved=resolved)
