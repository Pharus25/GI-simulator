"""鹿野院平藏：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 四段伤害 [param4]"""
    return DEFINITION.damage('normal_attack_4_hit_1', level, level_mode)


def normal_attack_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 四段伤害 [param5]"""
    return DEFINITION.damage('normal_attack_4_hit_2', level, level_mode)


def normal_attack_4_hit_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 四段伤害 [param6]"""
    return DEFINITION.damage('normal_attack_4_hit_3', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不动流格斗术 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """勠心拳 · 技能伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """聚风蹴 · 不动流·真空弹伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def windmuster_iris(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """聚风蹴 · 聚风真眼伤害"""
    return DEFINITION.damage('windmuster_iris', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: bool = False) -> SkillAction:
    return DEFINITION.action('skill_hold' if hold else 'skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
