"""天空之脊：普通攻击速度与真空刃的按帧触发。"""
from gi_simulator.battle.hooks import BattleAdapter
from ...explanation import explain
from ..builds import resolve_weapon_properties
from .definition import COOLDOWN_SECONDS, ICD_KEY, SOURCE
from .mechanics import vacuum_blade_damage


def attack_speed(ctx):
    _, _, _, (_, atk_speed, _, _) = resolve_weapon_properties(ctx.member.weapon)
    return atk_speed / 100.0


def resolved(ctx, execution, skill):
    """装备者在场时普通攻击或重击命中：50% 概率一帧后造成一次真空刃物理伤害，冷却 2 秒（gcsim 同）。"""
    if skill.damage_type not in ('normal', 'charged'):
        return
    if ctx.active_id != ctx.owner:
        return
    if not ctx.ready(ICD_KEY):
        return
    _, _, _, (_, _, prob_percent, _) = resolve_weapon_properties(ctx.member.weapon)
    if ctx.random() > prob_percent / 100.0:
        return
    ctx.gate(ICD_KEY, COOLDOWN_SECONDS * 60, inclusive=True)
    damage = vacuum_blade_damage(ctx.member.weapon)
    explain(SOURCE, 'vacuum_blade', owner_id=ctx.owner, multiplier=damage.multiplier)
    ctx.schedule(ctx.frame + 1, lambda: ctx.start_action(damage))


def battle_adapter():
    return BattleAdapter(attack_speed=attack_speed, resolved=resolved)
