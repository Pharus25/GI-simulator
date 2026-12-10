"""迪希雅：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 重击循环伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 重击终结伤害"""
    return DEFINITION.damage('charged_attack_final', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂金剑斗术 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熔铁流狱 · 净焰昂藏伤害"""
    return DEFINITION.damage('skill_initial', level, level_mode)


def skill_recast(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熔铁流狱 · 剑域炽焰伤害"""
    return DEFINITION.damage('skill_recast', level, level_mode)


def skill_field(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """熔铁流狱 · 领域伤害（攻击力部分）"""
    return DEFINITION.damage('skill_field', level, level_mode)


def flame_manes_fist(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎啸狮子咬 · 炽鬃拳伤害（攻击力部分）"""
    return DEFINITION.damage('flame_manes_fist', level, level_mode)


def incineration_drive(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎啸狮子咬 · 焚落踢伤害（攻击力部分）"""
    return DEFINITION.damage('incineration_drive', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_recast(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_recast', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
