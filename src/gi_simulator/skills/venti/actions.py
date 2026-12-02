"""温迪动作与分量的只读访问入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

NORMAL_KEYS = {
    1: ('normal_attack_1_hit_1', 'normal_attack_1_hit_2'),
    2: ('normal_attack_2',),
    3: ('normal_attack_3',),
    4: ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    5: ('normal_attack_5',),
    6: ('normal_attack_6',),
}
PLUNGE_KEYS = {'collision': 'plunge_collision', 'low': 'low_plunge', 'high': 'high_plunge'}


def normal_attack(step: int, level: int, mode: str = 'base') -> list[Skill]:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Venti normal attack has steps 1 to 6, got {step!r}')
    return [DEFINITION.damage(key, level, mode) for key in NORMAL_KEYS[step]]


def aimed_shot(level: int, mode: str = 'base') -> Skill:
    return DEFINITION.damage('aimed_shot', level, mode)


def charged_attack(level: int, mode: str = 'base') -> Skill:
    return DEFINITION.damage('charged_attack', level, mode)


def plunge_attack(kind: str, level: int, mode: str = 'base') -> Skill:
    if kind not in PLUNGE_KEYS:
        raise ValueError(f'Plunge attack kind must be collision, low or high, got {kind!r}')
    return DEFINITION.damage(PLUNGE_KEYS[kind], level, mode)


def skill(level: int, mode: str = 'base', *, hold: bool = False) -> SkillAction:
    return DEFINITION.action('skill_hold' if hold else 'skill', level, mode)


def burst(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, mode)


def burst_dot(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('burst_dot', level, mode)


def burst_absorb(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('burst_absorb', level, mode)
