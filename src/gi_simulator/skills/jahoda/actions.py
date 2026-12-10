"""雅珂达：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 二段伤害（每段，共两段）"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 瞄准射击"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 满蓄力瞄准射击"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """见机行矢 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def flask_unfilled(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """奇策·财富分配方案 · 秘藏瓶未装满伤害"""
    return DEFINITION.damage('flask_unfilled', level, level_mode)


def flask_filled(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """奇策·财富分配方案 · 秘藏瓶装满伤害"""
    return DEFINITION.damage('flask_filled', level, level_mode)


def meowball_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """奇策·财富分配方案 · 猫猫球伤害（风元素占位，结算时改写为秘藏瓶吸收的元素）"""
    return DEFINITION.damage('meowball', level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秘器·猎人的七道具 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def robot_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秘器·猎人的七道具 · 猫型家用互助协调器伤害（风元素占位，结算时改写为吸收的元素）"""
    return DEFINITION.damage('robot', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if n not in (1, 2, 3):
        raise ValueError('Jahoda has three normal attack hits')
    return DEFINITION.action(f'normal_attack_{n}', level, level_mode)


def cast_aimed_shot(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('aimed_shot', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """满蓄力瞄准射击。"""
    return DEFINITION.action('charged_attack', level, level_mode)


def cast_background(key: str, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """按帧适配器安排的后台动作（flask_unfilled / flask_filled / meowball / meowball_c1 / robot_<元素> / robot_heal），
    显式接口也可直接调用。"""
    return DEFINITION.action(key, level, level_mode)
