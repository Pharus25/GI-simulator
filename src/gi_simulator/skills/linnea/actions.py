"""莉奈娅：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.enums import Reaction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

LCR = Reaction.LUNAR_CRYSTALLIZE


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 瞄准射击"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 满蓄力瞄准射击"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """捕获方案 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def lumi_pummel(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """对策·露米呀吼吼！ · 露米捶捶乱打单段伤害（每次攻击 2 段）"""
    return DEFINITION.damage('lumi_pummel', level, level_mode)


def lumi_heavy(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """对策·露米呀吼吼！ · 露米加力重锤伤害（视为月结晶反应伤害）"""
    return DEFINITION.damage('lumi_heavy', level, level_mode).model_copy(update={'reaction_damage': LCR})


def lumi_megaton(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """对策·露米呀吼吼！ · 露米百万吨重锤伤害（视为月结晶反应伤害）"""
    return DEFINITION.damage('lumi_megaton', level, level_mode).model_copy(update={'reaction_damage': LCR})


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_feed(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_feed', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
