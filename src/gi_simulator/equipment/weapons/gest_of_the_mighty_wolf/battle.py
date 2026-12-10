"""狼的武功歌：10% 普攻攻速与四风诗系/限频的按帧到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from .definition import ATTACK_SPEED_PERCENT, STACKS_KEY, ICD_KEY
from .mechanics import expire_in_place


def attack_speed(ctx):
    """gcsim 只在普通攻击状态中生效：在装备者上一段普攻动画内开始的下一段普攻（首段不加速）。"""
    if not normal_attack_ongoing(ctx) or ctx.foreground.actor != ctx.owner:
        return 0
    return ATTACK_SPEED_PERCENT / 100.0


def expire_state(ctx, key, target):
    if key not in (STACKS_KEY, ICD_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(attack_speed=attack_speed, expire_state=expire_state)
