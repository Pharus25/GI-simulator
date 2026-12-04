"""闲云：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """清风散花词 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skyladder(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """朝起鹤云 · 步天梯技能伤害"""
    return DEFINITION.damage('skyladder', level, level_mode)


def driftcloud_wave(leaps: int = 1, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """朝起鹤云 · 1/2/3 次步天梯后的闲云冲击波伤害"""
    if leaps not in (1, 2, 3):
        raise ValueError(f'Driftcloud Wave leaps must be 1, 2, or 3, got {leaps!r}')
    return DEFINITION.damage(f'driftcloud_wave_{leaps}', level, level_mode)


def driftcloud_wave_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """朝起鹤云 · 一段闲云冲击波伤害"""
    return DEFINITION.damage('driftcloud_wave_1', level, level_mode)


def driftcloud_wave_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """朝起鹤云 · 二段闲云冲击波伤害"""
    return DEFINITION.damage('driftcloud_wave_2', level, level_mode)


def driftcloud_wave_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """朝起鹤云 · 三段闲云冲击波伤害"""
    return DEFINITION.damage('driftcloud_wave_3', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """暮集竹星 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def starwicker(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """暮集竹星 · 竹星伤害"""
    return DEFINITION.damage('starwicker', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_2(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_2', level, level_mode)


def cast_skill_3(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_3', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_burst_heal_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst_heal_tick', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('low_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('high_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action
