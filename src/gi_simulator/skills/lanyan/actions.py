"""蓝砚：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 二段伤害（第一击）"""
    return DEFINITION.damage('normal_attack_2_hit_1', level, level_mode)


def normal_attack_2_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 二段伤害（第二击）"""
    return DEFINITION.damage('normal_attack_2_hit_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 三段伤害（第一击）"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 三段伤害（第二击）"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 重击伤害（每段，共三段）"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玄鸾画水 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def ring_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """凤缕随翦舞 · 翦月环伤害（每段）"""
    return DEFINITION.damage('ring', level, level_mode)


def ring_absorbed_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """四戈封刀灵卜 · 翦月环附加的转化元素伤害（原本的 50%，元素为风元素占位，施放时改写）"""
    return DEFINITION.damage('ring_absorbed', level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """鹍弦踏月出 · 技能伤害（每段，共三段）"""
    return DEFINITION.damage('burst', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_ring(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('ring', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
