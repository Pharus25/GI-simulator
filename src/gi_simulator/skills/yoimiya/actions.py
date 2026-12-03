"""宵宫：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFAULT_KINDLING_TRAVEL, DEFAULT_TRAVEL, DEFINITION

NORMAL_KEYS = {
    1: ('normal_attack_1_hit_1', 'normal_attack_1_hit_2'),
    2: ('normal_attack_2',),
    3: ('normal_attack_3',),
    4: ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    5: ('normal_attack_5',),
}


def normal_attack_1_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_1_hit_1', level, level_mode)


def normal_attack_1_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_1_hit_2', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_4_hit_1', level, level_mode)


def normal_attack_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_4_hit_2', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def normal_attack(step: int, *, level: int | None = None, level_mode: LevelMode = 'base') -> list[Skill]:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Yoimiya normal attack step must be 1..5, got {step!r}')
    return [DEFINITION.damage(key, level, level_mode) for key in NORMAL_KEYS[step]]


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('charged_attack', level, level_mode)


def kindling_arrow(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('kindling_arrow', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('high_plunge', level, level_mode)


def plunge_attack(height: str = 'high', *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    if height not in ('collision', 'low', 'high'):
        raise ValueError(f'Yoimiya plunge height must be collision/low/high, got {height!r}')
    key = 'plunge_collision' if height == 'collision' else f'{height}_plunge'
    return DEFINITION.damage(key, level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('burst', level, level_mode)


def aurous_blaze(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('aurous_blaze', level, level_mode)


def c6_kindling_arrow(step: int, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Yoimiya C6 kindling step must be 1..5, got {step!r}')
    return DEFINITION.damage(f'c6_kindling_{step}', level, level_mode)


def cast_normal_attack(step: int, *, travel: int = DEFAULT_TRAVEL, level: int = 10,
                       level_mode: LevelMode = 'base') -> SkillAction:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Yoimiya normal attack step must be 1..5, got {step!r}')
    action = DEFINITION.action(f'normal_attack_{step}', level, level_mode)
    return action.model_copy(update={'params': {'travel': travel}}) if travel != DEFAULT_TRAVEL else action


def cast_aimed_shot(*, travel: int = DEFAULT_TRAVEL, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    action = DEFINITION.action('aimed_shot', level, level_mode)
    return action.model_copy(update={'params': {'travel': travel}}) if travel != DEFAULT_TRAVEL else action


def cast_charged_attack(*, hold: int = 1, travel: int = DEFAULT_TRAVEL,
                        kindling_travel: int = DEFAULT_KINDLING_TRAVEL,
                        level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    params = {}
    if hold != 1:
        params['hold'] = hold
    if travel != DEFAULT_TRAVEL:
        params['travel'] = travel
    if kindling_travel != DEFAULT_KINDLING_TRAVEL:
        params['kindling_travel'] = kindling_travel
    action = DEFINITION.action('charged_attack', level, level_mode)
    return action.model_copy(update={'params': params}) if params else action


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_aurous_blaze(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('aurous_blaze', level, level_mode)
