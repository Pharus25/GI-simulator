"""米提亚：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.enums import Reaction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('high_plunge', level, level_mode)


def implosion(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('implosion', level, level_mode)


def implosion_conduct(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('implosion_conduct', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.STELLAR_CONDUCT},
    )


def skill_tap(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('skill_tap', level, level_mode)


def skill_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('skill_hold', level, level_mode)


def core_steady(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('core_steady', level, level_mode)


def core_consume(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('core_consume', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.STELLAR_CONDUCT},
    )


def core_detonate(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('core_detonate', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.STELLAR_CONDUCT},
    )


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('burst', level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_charged(*, beacons: int | None = None, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    params = {} if beacons is None else {'beacons': beacons}
    return DEFINITION.action('charged_attack', level, level_mode).model_copy(update={'params': params})


def cast_skill(*, hold: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold' if hold else 'skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
