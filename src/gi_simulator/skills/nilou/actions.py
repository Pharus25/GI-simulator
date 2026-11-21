"""妮露：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_dance(step: int) -> SkillAction:
    """翩转或祷月状态下的第 ``step`` 段剑舞步（按施放战技时的等级计算）。"""
    return DEFINITION.action(f'dance_{step}', 10, 'final')


def cast_whirl(step: int) -> SkillAction:
    """翩转状态下的第 ``step`` 段旋舞步。"""
    return DEFINITION.action(f'whirl_{step}', 10, 'final')


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
