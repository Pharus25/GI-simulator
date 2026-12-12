"""九条裟罗：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 瞄准射击"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 满蓄力瞄准射击"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """天狗传弓术 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def tengu_juurai_ambush(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """鸦羽天狗霆雷召咒 · 天狗咒雷·伏伤害"""
    return DEFINITION.damage('tengu_juurai_ambush', level, level_mode)


def tengu_juurai_ambush_c2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """鸦羽 · 天狗咒雷·伏（二命 30% 伤害）"""
    return DEFINITION.damage('tengu_juurai_ambush_c2', level, level_mode)


def tengu_juurai_titanbreaker(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """煌煌千道镇式 · 天狗咒雷·金刚坏伤害"""
    return DEFINITION.damage('tengu_juurai_titanbreaker', level, level_mode)


def tengu_juurai_stormcluster(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """煌煌千道镇式 · 天狗咒雷·雷砾伤害"""
    return DEFINITION.damage('tengu_juurai_stormcluster', level, level_mode)


def cast_charged_attack(*, hold: int = 1, travel: int = 10,
                        level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode).model_copy(
        update={'params': {'hold': hold, 'travel': travel}},
    )


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
