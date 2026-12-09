"""瓦列里：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 三段伤害。"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 普通重击伤害。"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def mortar_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 臼炮直射·抵近轰击伤害（消耗至少 40 点冲击势能）。"""
    return DEFINITION.damage('mortar_shot', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """近卫战法·盾剑攻斥 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """攻势防御·堡垒骤进 · 技能伤害。"""
    return DEFINITION.damage('skill_damage', level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """火力焦点·雷霰急袭 · 技能伤害。"""
    return DEFINITION.damage('burst_initial', level, level_mode)


def salvo_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """火力焦点·雷霰急袭 · 雷霰重弹伤害。"""
    return DEFINITION.damage('salvo_tick', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_mortar_shot(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('mortar_shot', level, level_mode)


def cast_salvo_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('salvo_tick', level, level_mode)
