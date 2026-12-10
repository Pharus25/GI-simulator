"""法尔伽：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害（*_elem 分量为未转化的元素），例如 ``damage('four_winds_elem', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）；狂飙突进中改用元素战技等级与倍率。"""
    if n not in range(1, 6):
        raise ValueError('Varka normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """重击；狂飙突进中有四风将起可用次数（或六命免费）且队伍有转化元素时为苍噬。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按烈风终坠：进入狂飙突进；模式中且队伍有转化元素时等同于 ``cast_four_winds``。"""
    return _action('skill', level, level_mode)


def cast_four_winds(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('four_winds', level, level_mode)


def cast_azure_devour(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('azure_devour', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """我即朔风：第一段按队伍转化元素（无则风），第二段风元素；延长狂飙突进。"""
    return _action('burst', level, level_mode)
