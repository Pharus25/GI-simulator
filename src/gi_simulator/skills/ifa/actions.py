"""伊法：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "祛风妙仪 · 一段伤害"
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "祛风妙仪 · 二段伤害"
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "祛风妙仪 · 三段伤害"
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "祛风妙仪 · 重击伤害"
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "祛风妙仪 · 下坠期间伤害"
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "祛风妙仪 · 低空坠地冲击伤害"
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "祛风妙仪 · 高空坠地冲击伤害"
    return DEFINITION.damage('high_plunge', level, level_mode)


def tonic_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "空天疾护 · 秘药弹伤害"
    return DEFINITION.damage('tonic_shot', level, level_mode)


def c6_tonic_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "羽结所庇的诺言 · 额外秘药弹伤害"
    return DEFINITION.damage('c6_tonic_shot', level, level_mode)


def burst_skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "复合镇静域 · 技能伤害"
    return DEFINITION.damage('burst_skill', level, level_mode)


def sedation_mark(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "复合镇静域 · 镇静标记伤害"
    return DEFINITION.damage('sedation_mark', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
