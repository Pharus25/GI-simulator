"""夏沃蕾：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_skill(*, hold: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按，或长按（持有超量装药弹头时发射弹头）。"""
    return DEFINITION.action('skill_hold' if hold else 'skill', level, level_mode)


def cast_arkhe(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """流涌之刃（按帧战斗在战技命中后自动触发，10 秒一次）。"""
    return DEFINITION.action('arkhe', level, level_mode)


def cast_c2_explosion() -> SkillAction:
    return DEFINITION.action('c2_explosion', 10, 'final')


def cast_heal_tick() -> SkillAction:
    return DEFINITION.action('heal_tick', 10, 'final')


def cast_c6_heal() -> SkillAction:
    return DEFINITION.action('c6_heal', 10, 'final')


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
