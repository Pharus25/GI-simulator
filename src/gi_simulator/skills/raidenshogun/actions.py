"""雷电将军：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, isshin: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """第 ``index`` 段普攻；``isshin=True`` 为梦想一心状态下的攻击（按施放爆发时的等级计算）。"""
    return DEFINITION.action(f"{'isshin_' if isshin else ''}normal_attack_{index}", level, level_mode)


def cast_charged(*, isshin: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('isshin_charged_attack' if isshin else 'charged_attack', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
