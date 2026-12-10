"""恰斯卡：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, MAGAZINE
from .mechanics import TAP


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """单段伤害分量；``shining_shell`` / ``radiant_shell`` 为风元素占位，元素由装填结果决定。"""
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放灵缰追影：共鸣伤害并进入夜魂加持。"""
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_exit() -> SkillAction:
    """夜魂加持期间再次施放灵缰追影：结束加持。"""
    return DEFINITION.action('skill_exit', 10, 'final')


def cast_tap(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """夜魂加持期间的多重瞄准点按。"""
    return DEFINITION.action(TAP, level, level_mode)


def cast_volley(shells: int = MAGAZINE, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """夜魂加持期间的多重瞄准长按，装填 ``shells``（1～6）枚追影弹后发射。"""
    if not 1 <= shells <= MAGAZINE:
        raise ValueError(f'shells must be between 1 and {MAGAZINE}')
    return DEFINITION.action(f'charged_shadowhunt_{shells}', level, level_mode)


def cast_blessing_dash() -> SkillAction:
    """夜魂加持期间冲刺，额外消耗夜魂值。"""
    return DEFINITION.action('blessing_dash', 10, 'final')


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_burning_shell(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """突破四：夜魂迸发时的流焰追影弹（元素由 ``ChascaInputs.burning_element`` 给出）。"""
    return DEFINITION.action('burning_shell', level, level_mode)
