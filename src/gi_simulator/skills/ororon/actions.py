"""欧洛伦：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放黯声回响：秘仪伤害并召唤超音灵眼（显式接口由调用方用 ``cast_soundwave`` 结算每次攻击）。"""
    return DEFINITION.action('burst', level, level_mode)


def cast_soundwave(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """超音灵眼的一次音波碰撞。"""
    return DEFINITION.action('soundwave', level, level_mode)
