"""塔利雅：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 三段伤害（第一击）"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 三段伤害（第二击）"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 重击伤害（第一剑）"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 重击伤害（第二剑）"""
    return DEFINITION.damage('charged_attack_hit_2', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """西风剑术·祭仪 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣浸的礼典 · 雾雨秘迹爆炸伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """纯耀的祷咏 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
