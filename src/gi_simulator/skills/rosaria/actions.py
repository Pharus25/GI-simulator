"""罗莎莉亚：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 五段第一击"""
    return DEFINITION.damage('normal_attack_5_hit_1', level, level_mode)


def normal_attack_5_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 五段第二击"""
    return DEFINITION.damage('normal_attack_5_hit_2', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """教会枪术 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """噬罪的告解 · 第一段伤害"""
    return DEFINITION.damage('skill_hit_1', level, level_mode)


def skill_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """噬罪的告解 · 第二段伤害"""
    return DEFINITION.damage('skill_hit_2', level, level_mode)


def burst_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """终命的圣礼 · 第一段伤害"""
    return DEFINITION.damage('burst_hit_1', level, level_mode)


def burst_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """终命的圣礼 · 第二段伤害"""
    return DEFINITION.damage('burst_hit_2', level, level_mode)


def lance_dot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """终命的圣礼 · 冰枪持续伤害"""
    return DEFINITION.damage('lance_dot', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', nobehind: int = 0) -> SkillAction:
    action = DEFINITION.action('skill', level, level_mode)
    return action.model_copy(update={'params': {'nobehind': nobehind}}) if nobehind else action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_lance_tick(*, level: int = 10, level_mode: LevelMode = 'final') -> SkillAction:
    return DEFINITION.action('lance_tick', level, level_mode)
