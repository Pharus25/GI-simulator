"""洛恩：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_5_hit_1', level, level_mode)


def normal_attack_5_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_5_hit_2', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('high_plunge', level, level_mode)


def qimou_normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_normal_attack_1', level, level_mode)


def qimou_normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_normal_attack_2', level, level_mode)


def qimou_normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_normal_attack_3', level, level_mode)


def qimou_normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_normal_attack_4', level, level_mode)


def qimou_normal_attack_5_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_normal_attack_5_hit_1', level, level_mode)


def qimou_normal_attack_5_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_normal_attack_5_hit_2', level, level_mode)


def qimou_charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_charged_attack', level, level_mode)


def qimou_plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_plunge_collision', level, level_mode)


def qimou_low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_low_plunge', level, level_mode)


def qimou_high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('qimou_high_plunge', level, level_mode)


def skill_etched(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('skill_etched', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('burst', level, level_mode)


def c2_blade() -> Skill:
    return DEFINITION.damage('c2_blade', 1, 'final')


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_etched(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_etched', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
