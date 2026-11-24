"""玛拉妮：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """单段伤害分量（``shark_bite`` 为不含浪势充能的基础倍率）。"""
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_bite(*, surging: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """夜魂加持期间的鲨鲨撕咬；``surging`` 需 3 层浪势充能。"""
    return DEFINITION.action('surging_bite' if surging else 'shark_bite', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_exit() -> SkillAction:
    return DEFINITION.action('skill_exit', 10, 'final')


def cast_surf(kind: str) -> SkillAction:
    """夜魂加持期间的冲浪冲刺（``dash``）或跳跃（``jump``），消耗夜魂值。"""
    return DEFINITION.action(f'surf_{kind}', 10, 'final')


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
