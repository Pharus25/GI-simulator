"""安柏：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 瞄准射击"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 满蓄力瞄准射击"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """神射手 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def bunny_explode(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """爆弹玩偶 · 爆炸伤害"""
    return DEFINITION.damage('bunny_explode', level, level_mode)


def burst_arrow(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箭雨 · 箭雨单次伤害"""
    return DEFINITION.damage('burst_arrow', level, level_mode)


def cast_charged_attack(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    hold: int = 1,
    travel: int = 10,
    weakspot: int = 0,
    bunny: int = 0,
) -> SkillAction:
    return DEFINITION.action(
        'charged_attack',
        level,
        level_mode,
    ).model_copy(update={'params': {'hold': hold, 'travel': travel, 'weakspot': weakspot, 'bunny': bunny}})


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: int = 0) -> SkillAction:
    return DEFINITION.action('skill', level, level_mode).model_copy(update={'params': {'hold': hold}})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
