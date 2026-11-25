"""黄金的血潮的按帧到期与三层攻击速度。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from ..builds import resolve_weapon_properties
from .definition import STACKS_KEY, ICD_KEY, MAX_STACKS
from .mechanics import expire_in_place


def expire_state(ctx, key, target):
    if key not in (STACKS_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def attack_speed(ctx):
    """三层时提高普通攻击的攻击速度；gcsim 只在普通攻击状态中生效，即在上一段普攻动画中开始的下一段普攻。"""
    if ctx.equipment_state().stacks < MAX_STACKS or not normal_attack_ongoing(ctx):
        return 0
    if ctx.foreground.actor != ctx.owner:
        return 0
    return resolve_weapon_properties(ctx.member.weapon)[3][4] / 100


def battle_adapter():
    return BattleAdapter(expire_state=expire_state, attack_speed=attack_speed)
