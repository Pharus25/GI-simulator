"""天空之翼：小范围物理伤害的概率触发与冷却。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from ..builds import resolve_weapon_properties
from .definition import ICD_KEY, SOURCE
from .mechanics import harp_proc_damage


def resolved(ctx, execution, skill):
    """装备者在场时攻击命中：按精炼概率一帧后造成 125% 攻击力物理伤害（gcsim 同）。"""
    if ctx.active_id != ctx.owner:
        return
    if not ctx.ready(ICD_KEY):
        return
    _, _, _, (_, prob_percent, cooldown_seconds) = resolve_weapon_properties(ctx.member.weapon)
    if ctx.random() > prob_percent / 100.0:
        return
    ctx.gate(ICD_KEY, round(cooldown_seconds * 60), inclusive=True)
    damage = harp_proc_damage(ctx.member.weapon)
    explain(SOURCE, 'proc', owner_id=ctx.owner, multiplier=damage.multiplier)
    ctx.schedule(ctx.frame + 1, lambda: ctx.start_action(damage))


def battle_adapter():
    return BattleAdapter(resolved=resolved)
