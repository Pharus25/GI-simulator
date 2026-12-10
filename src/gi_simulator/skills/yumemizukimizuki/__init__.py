"""梦见月瑞希（Yumemizuki Mizuki）：普攻三段、秋沙歌枕巡礼（梦浮、持续攻击、扩散增伤）、
安乐秘汤疗法（小貘与梦见风名物点心）、突破与命座。"""
from .actions import (
    burst_damage,
    cast_burst,
    cast_charged_attack,
    cast_cloud,
    cast_high_plunge,
    cast_low_plunge,
    cast_normal_attack,
    cast_plunge_collision,
    cast_skill,
    cast_skill_cancel,
    cast_snack,
    charged_attack,
    cloud,
    damage,
    high_plunge,
    low_plunge,
    normal_attack,
    plunge_collision,
    skill_damage,
    snack,
)
from .definition import CHARACTER_ID, DEFINITION, ENERGY_MAX, MECHANISMS, talent_level
from .mechanics import apply_c1_mark, expire
from .models import YumemizukimizukiState
