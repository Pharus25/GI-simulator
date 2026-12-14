"""旅行者（草）：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 重击伤害 [第一击]"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base',
                         variant: str = 'lumine') -> Skill:
    """异邦草翦 · 重击伤害 [第二击]"""
    component = 'charged_attack_hit_2_aether' if variant == 'aether' else 'charged_attack_hit_2'
    return DEFINITION.damage(component, level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦草翦 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """草缘剑 · 技能伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def lamp_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """偃草若化 · 草灯莲攻击伤害"""
    return DEFINITION.damage('lamp_tick', level, level_mode)


def lamp_explode(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """偃草若化 · 激烈爆发伤害"""
    return DEFINITION.damage('lamp_explode', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_lamp_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('lamp_tick', level, level_mode)


def cast_lamp_explode(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('lamp_explode', level, level_mode)
