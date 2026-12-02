"""阿贝多动作与分量的只读访问入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

NORMAL_KEYS = {
    1: ('normal_attack_1',),
    2: ('normal_attack_2',),
    3: ('normal_attack_3',),
    4: ('normal_attack_4',),
    5: ('normal_attack_5',),
}
CHARGED_KEYS = ('charged_attack_1', 'charged_attack_2')
PLUNGE_KEYS = {'collision': 'plunge_collision', 'low': 'low_plunge', 'high': 'high_plunge'}


def normal_attack(step: int, level: int = 10, mode: str = 'base') -> list[Skill]:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Albedo normal attack has steps 1 to 5, got {step!r}')
    return [DEFINITION.damage(key, level, mode) for key in NORMAL_KEYS[step]]


def charged_attack(level: int = 10, mode: str = 'base') -> list[Skill]:
    return [DEFINITION.damage(key, level, mode) for key in CHARGED_KEYS]


def plunge_attack(kind: str, level: int = 10, mode: str = 'base') -> Skill:
    if kind not in PLUNGE_KEYS:
        raise ValueError(f'Plunge attack kind must be collision, low or high, got {kind!r}')
    return DEFINITION.damage(PLUNGE_KEYS[kind], level, mode)


def skill(level: int = 10, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, mode)


def transient_blossom(level: int = 10, mode: str = 'base') -> Skill:
    return DEFINITION.damage('transient_blossom', level, mode)


def burst(level: int = 10, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, mode)


def fatal_blossom(level: int = 10, mode: str = 'base') -> Skill:
    return DEFINITION.damage('fatal_blossom', level, mode)
