"""苍翠猎弓：普通攻击或重击命中概率生成风之眼（9 次物理伤害）与精炼冷却。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from ...explanation import explain
from ..builds import resolve_weapon_properties
from .definition import (
    CYCLONE_DELAY_FRAMES,
    CYCLONE_INTERVAL_FRAMES,
    CYCLONE_TICKS,
    ICD_KEY,
    PROC_CHANCE,
    SOURCE,
)
from .mechanics import cyclone_proc_damage


def resolved(ctx, execution, skill):
    """装备者在场时普攻/重击命中：50% 概率生成风之眼，冷却仅在成功生成后开始（gcsim 同）。"""
    if ctx.active_id != ctx.owner:
        return
    if skill.damage_type not in ('normal', 'charged'):
        return
    if not ctx.ready(ICD_KEY):
        return
    if ctx.random() > PROC_CHANCE:
        return
    _, _, _, (_, cooldown_seconds) = resolve_weapon_properties(ctx.member.weapon)
    ctx.gate(ICD_KEY, round(cooldown_seconds * 60), inclusive=True)
    snapshot = capture_stat_snapshot(ctx.world, ctx.index)
    damage = cyclone_proc_damage(ctx.member.weapon)
    explain(SOURCE, 'cyclone', owner_id=ctx.owner, multiplier=damage.multiplier, cooldown=cooldown_seconds)
    for tick in range(CYCLONE_TICKS):
        delay = tick * CYCLONE_INTERVAL_FRAMES + CYCLONE_DELAY_FRAMES
        ctx.schedule(
            ctx.frame + delay,
            lambda dmg=damage, snap=snapshot: ctx.start_action(dmg, snapshot=snap),
        )


def battle_adapter():
    return BattleAdapter(resolved=resolved)
