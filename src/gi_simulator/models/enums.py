"""Simulator-specific stat and reaction choices."""
from enum import Enum
from typing import Literal


class ScalingStat(str, Enum):
    ATTACK = "attack"  # 攻击力
    HP = "hp"  # 生命值
    DEFENSE = "defense"  # 防御力
    ELEMENTAL_MASTERY = 'elemental_mastery'  # 元素精通（例如直接月绽放）


class Reaction(str, Enum):
    VAPORIZE = "vaporize"  # 蒸发
    MELT = "melt"  # 融化
    FREEZE = 'freeze'
    ELECTRO_CHARGED = 'electro_charged'
    OVERLOADED = 'overloaded'
    SUPERCONDUCT = 'superconduct'
    SWIRL = 'swirl'
    CRYSTALLIZE = 'crystallize'
    BURNING = 'burning'
    BLOOM = 'bloom'
    QUICKEN = 'quicken'
    AGGRAVATE = 'aggravate'
    SPREAD = 'spread'
    HYPERBLOOM = 'hyperbloom'
    BURGEON = 'burgeon'
    STELLAR_SWIRL = 'stellar_swirl'
    SHATTER = 'shatter'
    LUNAR_CHARGED = 'lunar_charged'
    LUNAR_BLOOM = 'lunar_bloom'
    LUNAR_CRYSTALLIZE = 'lunar_crystallize'
    STELLAR_CONDUCT = 'stellar_conduct'


# Only these reactions have damage formulas in the skill-hit calculator.
AmplifyingReaction = Literal[Reaction.VAPORIZE, Reaction.MELT]
HitReaction = Literal[Reaction.VAPORIZE, Reaction.MELT, Reaction.AGGRAVATE, Reaction.SPREAD]
