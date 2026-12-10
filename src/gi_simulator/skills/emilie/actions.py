"""艾梅莉埃：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """单段伤害：``skill`` / ``case_level1`` / ``case_level2`` / ``spiritbreath`` / ``case_level3`` / ``cleardew`` 及普攻各段。"""
    return DEFINITION.damage(key, level, level_mode)


def action(key: str, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """完整动作：``skill``、``burst``，以及柔灯之匣的 ``case_attack`` / ``case_attack_2`` / ``case_attack_3``、
    ``spiritbreath``、``cleardew``（按帧战斗由适配器在后台施放）。"""
    return DEFINITION.action(key, level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return action('skill', level=level, level_mode=level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return action('burst', level=level, level_mode=level_mode)
