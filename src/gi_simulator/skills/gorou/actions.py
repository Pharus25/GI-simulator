"""五郎：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 瞄准射击"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 满蓄力瞄准射击"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呲牙裂扇箭 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """犬坂吠吠方圆阵 · 技能伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """兽牙逐突形胜战法 · 技能伤害"""
    return DEFINITION.damage('burst_initial', level, level_mode)


def crystal_collapse(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """兽牙逐突形胜战法 · 岩晶崩破伤害"""
    return DEFINITION.damage('crystal_collapse', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_crystal_collapse(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('crystal_collapse', level, level_mode)
