"""效果的按帧到期与普通攻击速度。

gcsim 的攻速增益只在角色处于普通攻击状态时有值，而普攻在动作开始时读取攻速：接在普通攻击后的普攻才加速，接在重击、
冲刺、切人等之后的第一段普攻不加速。本项目按上一个前台动作的类别判断（等待不清除，gcsim 动画结束后回到空闲状态）。
"""
from gi_simulator.battle.hooks import BattleAdapter
from .definition import ATTACK_SPEED, WINDOW_KEY
from .mechanics import expire_in_place


def attack_speed(ctx):
    return ATTACK_SPEED / 100 if ctx.equipment_state().active and ctx.previous_category == 'normal' else 0


def expire_state(ctx, key, target):
    if key != WINDOW_KEY:
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(attack_speed=attack_speed, expire_state=expire_state)
