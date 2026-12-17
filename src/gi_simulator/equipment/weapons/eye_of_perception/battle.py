"""昭心：普攻/重击命中后 50% 概率发射锁面板物理法球（10 帧延迟，单目标 1 次命中）。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.engine.snapshots import capture_stat_snapshot
from ...explanation import explain
from ..builds import resolve_weapon_properties
from .definition import ICD_KEY, ORB_DELAY_FRAMES, PROC_CHANCE, SOURCE
from .mechanics import orb_proc_damage


def resolved(ctx, execution, skill):
    """装备者普攻/重击命中后：不要求在场；判定成功才进冷却并在触发时锁面板、10 帧后命中。

    单目标模型下首个目标命中后已带 36 帧已弹射标记，无其他未标记敌人，故仅命中 1 次。
    """
    if skill.damage_type not in ('normal', 'charged'):
        return
    if not ctx.ready(ICD_KEY):
        return
    if not ctx.member.weapon.always_proc and ctx.random() >= PROC_CHANCE:
        explain(SOURCE, 'orb', owner_id=ctx.owner, triggered=False, reason='probability_failed')
        return
    _, _, _, (_, cooldown_seconds) = resolve_weapon_properties(ctx.member.weapon)
    # gcsim AddStatus，StatusIsActive 判断。
    ctx.gate(ICD_KEY, round(cooldown_seconds * 60), inclusive=True)
    snapshot = capture_stat_snapshot(ctx.world, ctx.index)
    damage = orb_proc_damage(ctx.member.weapon)
    explain(SOURCE, 'orb', owner_id=ctx.owner, multiplier=damage.multiplier, cooldown=cooldown_seconds)
    ctx.schedule(
        ctx.frame + ORB_DELAY_FRAMES,
        lambda dmg=damage, snap=snapshot: ctx.start_action(dmg, snapshot=snap),
    )


def battle_adapter():
    return BattleAdapter(resolved=resolved)
