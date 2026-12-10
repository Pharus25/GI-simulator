"""辛焱：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 三段伤害。"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 四段伤害。"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 重击循环伤害。"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 重击终结伤害。"""
    return DEFINITION.damage('charged_attack_final', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """炎舞 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_swing(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """热情拂扫 · 挥舞伤害。"""
    return DEFINITION.damage('skill_swing', level, level_mode)


def skill_dot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """热情拂扫 · 三级护盾持续伤害。"""
    return DEFINITION.damage('skill_dot', level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """叛逆刮弦 · 技能伤害。"""
    return DEFINITION.damage('burst_initial', level, level_mode)


def burst_dot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """叛逆刮弦 · 火元素持续伤害。"""
    return DEFINITION.damage('burst_dot', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hits: int = 1) -> SkillAction:
    """施放元素战技「热情拂扫」；hits 为命中敌人数（非负整数，默认 1）。"""
    if type(hits) is not int or hits < 0:
        raise ValueError(f'Xinyan skill hits must be a non-negative integer, got {hits!r}')
    return DEFINITION.action('skill', level, level_mode).model_copy(update={'params': {'hits': hits}})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放元素爆发「叛逆刮弦」。"""
    return DEFINITION.action('burst', level, level_mode)
