"""早柚：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 三段伤害 [第一击]"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 三段伤害 [第二击]"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_spin(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 重击循环伤害"""
    return DEFINITION.damage('charged_spin', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 重击终结伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """忍刀·终末番 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_windwheel(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜呼流·风隐急进 · 风风轮伤害"""
    return DEFINITION.damage('skill_windwheel', level, level_mode)


def skill_windwheel_elemental(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜呼流·风隐急进 · 风风轮附带元素伤害"""
    return DEFINITION.damage('skill_windwheel_elemental', level, level_mode)


def skill_kick_press(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜呼流·风隐急进 · 风风轮舞踢点按伤害"""
    return DEFINITION.damage('skill_kick_press', level, level_mode)


def skill_kick_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜呼流·风隐急进 · 风风轮舞踢长按伤害"""
    return DEFINITION.damage('skill_kick_hold', level, level_mode)


def skill_kick_elemental(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜呼流·风隐急进 · 风风轮舞踢长按附带元素伤害"""
    return DEFINITION.damage('skill_kick_elemental', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜呼流·影貉缭乱 · 技能发动伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def daruma(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜呼流·影貉缭乱 · 不倒貉貉伤害"""
    return DEFINITION.damage('daruma', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base',
               hold: int = 0, short_hold: int = 0) -> SkillAction:
    params = {}
    if hold:
        params['hold'] = hold
    if short_hold:
        params['short_hold'] = short_hold
    return DEFINITION.action('skill', level, level_mode).model_copy(update={'params': params})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
