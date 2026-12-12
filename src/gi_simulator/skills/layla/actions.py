"""莱依拉：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def charged_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 重击第一段"""
    return DEFINITION.damage('charged_1', level, level_mode)


def charged_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 重击第二段"""
    return DEFINITION.damage('charged_2', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熠辉轨度剑 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """垂裳端凝之夜 · 技能伤害"""
    return DEFINITION.damage('skill_initial', level, level_mode)


def shooting_star(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """垂裳端凝之夜 · 飞星伤害"""
    return DEFINITION.damage('shooting_star', level, level_mode)


def starlight_slug(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """星流摇床之梦 · 星光弹伤害"""
    return DEFINITION.damage('starlight_slug', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
