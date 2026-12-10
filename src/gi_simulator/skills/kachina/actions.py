"""卡齐娜：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 二段伤害第一击"""
    return DEFINITION.damage('normal_attack_2_hit_1', level, level_mode)


def normal_attack_2_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 二段伤害第二击"""
    return DEFINITION.damage('normal_attack_2_hit_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """嵴之啮咬 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def twirly_ride(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """出击，冲天转转！ · 冲天转转搭乘伤害"""
    return DEFINITION.damage('twirly_ride', level, level_mode)


def twirly_independent(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """出击，冲天转转！ · 冲天转转独立伤害"""
    return DEFINITION.damage('twirly_independent', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """现在，认真时间！ · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def c6_blast() -> Skill:
    """这一次，我一定要赢 · 六命岩元素范围伤害"""
    return DEFINITION.damage('c6_blast', 1, 'final')


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_skill_ride(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_ride', level, level_mode)


def cast_skill_dismount(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_dismount', level, level_mode)


def cast_ride_slam(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('ride_slam', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
