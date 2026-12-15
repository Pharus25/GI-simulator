"""钢轮弓：普通攻击速度加成与层数、限频到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from ..builds import resolve_weapon_properties
from .definition import ICD_KEY, STACKS_KEY
from .mechanics import expire_in_place


def attack_speed(ctx):
    """注能之矢每层按精炼提升普通攻击速度；下一动作开始时生效。"""
    stacks = ctx.equipment_state().stacks
    if not stacks:
        return 0.0
    _, _, _, (_, spd_per_stack) = resolve_weapon_properties(ctx.member.weapon)
    return (spd_per_stack * stacks) / 100.0


def expire_state(ctx, key, target):
    if key not in (STACKS_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(attack_speed=attack_speed, expire_state=expire_state)
