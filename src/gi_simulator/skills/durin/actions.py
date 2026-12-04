"""杜林：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 三段伤害第一击"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 三段伤害第二击"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """芒焰之翼斩 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_white(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """二元式·聚分熔炼 · 转变·白化之是伤害"""
    return DEFINITION.damage('skill_white', level, level_mode)


def skill_black_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """二元式·聚分熔炼 · 转变·黑度之否伤害第一段"""
    return DEFINITION.damage('skill_black_1', level, level_mode)


def skill_black_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """二元式·聚分熔炼 · 转变·黑度之否伤害第二段"""
    return DEFINITION.damage('skill_black_2', level, level_mode)


def skill_black_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """二元式·聚分熔炼 · 转变·黑度之否伤害第三段"""
    return DEFINITION.damage('skill_black_3', level, level_mode)


def burst_white_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """白化法·如光流变 · 伤害第一段"""
    return DEFINITION.damage('burst_white_1', level, level_mode)


def burst_white_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """白化法·如光流变 · 伤害第二段"""
    return DEFINITION.damage('burst_white_2', level, level_mode)


def burst_white_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """白化法·如光流变 · 伤害第三段"""
    return DEFINITION.damage('burst_white_3', level, level_mode)


def burst_black_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """黑度法·如星阴燃 · 伤害第一段"""
    return DEFINITION.damage('burst_black_1', level, level_mode)


def burst_black_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """黑度法·如星阴燃 · 伤害第二段"""
    return DEFINITION.damage('burst_black_2', level, level_mode)


def burst_black_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """黑度法·如星阴燃 · 伤害第三段"""
    return DEFINITION.damage('burst_black_3', level, level_mode)


def burst_white_dot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """白焰之龙伤害"""
    return DEFINITION.damage('burst_white_dot', level, level_mode)


def burst_black_dot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """黑蚀之龙伤害"""
    return DEFINITION.damage('burst_black_dot', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_white(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_white', level, level_mode)


def cast_skill_black(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_black', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base', travel: int | None = None) -> SkillAction:
    action = DEFINITION.action('burst', level, level_mode)
    return action if travel is None else action.model_copy(update={'params': {'travel': travel}})


def cast_burst_white_dot(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst_white_dot', level, level_mode)


def cast_burst_black_dot(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst_black_dot', level, level_mode)
