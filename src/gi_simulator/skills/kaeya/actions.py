"""凯亚：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 重击第一段伤害"""
    return DEFINITION.damage('charged_attack_1', level, level_mode)


def charged_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 重击第二段伤害"""
    return DEFINITION.damage('charged_attack_2', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """仪典剑术 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """霜袭 · 技能伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def icicle_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """凛冽轮舞 · 寒冰之棱伤害"""
    return DEFINITION.damage('icicle_tick', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_icicle_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('icicle_tick', level, level_mode)
