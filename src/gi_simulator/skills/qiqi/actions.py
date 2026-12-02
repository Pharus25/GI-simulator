"""七七动作与分量的只读访问入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

NORMAL_KEYS = {
    1: ('normal_attack_1',),
    2: ('normal_attack_2',),
    3: ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    4: ('normal_attack_4_hit_1', 'normal_attack_4_hit_2'),
    5: ('normal_attack_5',),
}
CHARGED_KEYS = ('charged_attack_hit_1', 'charged_attack_hit_2')
PLUNGE_KEYS = {'collision': 'plunge_collision', 'low': 'low_plunge', 'high': 'high_plunge'}


def normal_attack(step: int, level: int, mode: str = 'base') -> list[Skill]:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Qiqi normal attack has steps 1 to 5, got {step!r}')
    return [DEFINITION.damage(key, level, mode) for key in NORMAL_KEYS[step]]


def charged_attack(level: int, mode: str = 'base') -> list[Skill]:
    return [DEFINITION.damage(key, level, mode) for key in CHARGED_KEYS]


def plunge_attack(kind: str, level: int, mode: str = 'base') -> Skill:
    if kind not in PLUNGE_KEYS:
        raise ValueError(f'Plunge attack kind must be collision, low or high, got {kind!r}')
    return DEFINITION.damage(PLUNGE_KEYS[kind], level, mode)


def skill(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, mode)


def herald_tick(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('herald_tick', level, mode)


def coordinated(level: int, mode: str = 'base') -> SkillAction:
    """启示版寒病鬼差协同攻击（需要成员开启 ``revelation``）。"""
    return DEFINITION.action('coordinated', level, mode)


def herald_heal(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('herald_heal', level, mode)


def burst(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, mode)


def talisman_heal(level: int, mode: str = 'base') -> SkillAction:
    return DEFINITION.action('talisman_heal', level, mode)
