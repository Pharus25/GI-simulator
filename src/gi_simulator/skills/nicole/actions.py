"""尼可：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名取单段伤害，例如 ``damage('normal_attack_1')``、``damage('projection')``。"""
    return DEFINITION.damage(key, level, level_mode)


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return damage('normal_attack_3', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return damage('charged_attack', level, level_mode)


def skill_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return damage('skill', level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return damage('burst', level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if n not in (1, 2, 3):
        raise ValueError('Nicole has a three-hit normal attack')
    return DEFINITION.action(f'normal_attack_{n}', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
