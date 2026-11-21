"""白术：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_shield_tick() -> SkillAction:
    """无郤气护盾的一次刷新（后台周期动作，按施放爆发时的等级计算）。"""
    return DEFINITION.action('shield_tick', 10, 'final')
