"""阿罗夏：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

NORMAL_COMPONENTS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3_hit_1', 'normal_attack_3_hit_2',
                     'normal_attack_4', 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """单段伤害：普攻各段 / charged_attack / 下落攻击 / skill_press / skill_hold / field（轰霆猎场）/ tugarin（图加林）。"""
    return DEFINITION.damage(key, level, level_mode)


def skill_press(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """伏袭霆击 · 点按伤害"""
    return DEFINITION.damage('skill_press', level, level_mode)


def skill_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """伏袭霆击 · 长按伤害"""
    return DEFINITION.damage('skill_hold', level, level_mode)


def field_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """守猎进踞 · 轰霆猎场伤害"""
    return DEFINITION.damage('field', level, level_mode)


def tugarin_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """守猎进踞 · 图加林伤害"""
    return DEFINITION.damage('tugarin', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放守猎进踞：不造成伤害，开启轰霆猎场（之后的 field_tick / tugarin 由调用方或按帧适配器安排）。"""
    return DEFINITION.action('burst', level, level_mode)


def cast_field_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('field_tick', level, level_mode)


def cast_tugarin(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('tugarin', level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if n not in (1, 2, 3, 4):
        raise ValueError('Alyosha has four normal attack hits')
    return DEFINITION.action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode)
