"""旅行者（火）：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 重击伤害 [第一击]"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 重击伤害 [第二击]（荧）"""
    return DEFINITION.damage('charged_attack_hit_2', level, level_mode)


def charged_attack_hit_2_aether(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 重击伤害 [第二击]（空）"""
    return DEFINITION.damage('charged_attack_hit_2_aether', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦烈焰 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def blazing_threshold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """流火剑 · 焰烈之槛伤害"""
    return DEFINITION.damage('blazing_threshold', level, level_mode)


def skill_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """流火剑 · 长按伤害"""
    return DEFINITION.damage('skill_hold', level, level_mode)


def scorching_threshold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """流火剑 · 灼火之槛伤害"""
    return DEFINITION.damage('scorching_threshold', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """灼火燎原 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_blazing_threshold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('blazing_threshold', level, level_mode)


def cast_scorching_threshold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('scorching_threshold', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
