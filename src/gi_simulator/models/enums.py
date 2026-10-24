"""Simulator-specific stat and reaction choices."""
from enum import Enum


class ScalingStat(str, Enum):
    ATTACK = "attack"  # 攻击力
    HP = "hp"  # 生命值
    DEFENSE = "defense"  # 防御力


class Reaction(str, Enum):
    VAPORIZE = "vaporize"  # 蒸发
    MELT = "melt"  # 融化
