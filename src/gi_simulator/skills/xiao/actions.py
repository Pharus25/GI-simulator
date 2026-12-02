"""魈：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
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


def normal_attack(step: int, *, level: int | None = None, level_mode: LevelMode = 'base') -> list[Skill]:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Xiao normal attack has steps 1 to 6, got {step!r}')
    return [DEFINITION.damage(key, level, level_mode) for key in NORMAL_KEYS[step]]


def normal_attack_1_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 一段伤害 [param1]"""
    return DEFINITION.damage('normal_attack_1_hit_1', level, level_mode)


def normal_attack_1_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 一段伤害 [param2]"""
    return DEFINITION.damage('normal_attack_1_hit_2', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 四段伤害 [param5]"""
    return DEFINITION.damage('normal_attack_4_hit_1', level, level_mode)


def normal_attack_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 四段伤害 [param6]"""
    return DEFINITION.damage('normal_attack_4_hit_2', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def normal_attack_6(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 六段伤害"""
    return DEFINITION.damage('normal_attack_6', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_attack(kind: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    if kind not in PLUNGE_KEYS:
        raise ValueError(f'Plunge attack kind must be collision, low or high, got {kind!r}')
    return DEFINITION.damage(PLUNGE_KEYS[kind], level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """卷积微尘 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """风轮两立 · 技能伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('low_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    action = DEFINITION.action('high_plunge', level, level_mode)
    return action.model_copy(update={'params': {'collision': collision}}) if collision else action


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_burst_drain(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst_drain', level, level_mode)
