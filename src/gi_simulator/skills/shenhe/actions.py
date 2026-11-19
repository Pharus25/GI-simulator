"""申鹤：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('skill_press', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 一段伤害"
    return damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 二段伤害"
    return damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 三段伤害"
    return damage('normal_attack_3', level, level_mode)


def normal_attack_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 四段伤害 [param4]"
    return damage('normal_attack_4_hit_1', level, level_mode)


def normal_attack_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 四段伤害 [param5]"
    return damage('normal_attack_4_hit_2', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 五段伤害"
    return damage('normal_attack_5', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 重击伤害"
    return damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 下坠期间伤害"
    return damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 低空坠地冲击伤害"
    return damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "踏辰摄斗 · 高空坠地冲击伤害"
    return damage('high_plunge', level, level_mode)


def skill_press(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "仰灵威召将役咒 · 点按技能伤害"
    return damage('skill_press', level, level_mode)


def skill_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "仰灵威召将役咒 · 长按技能伤害"
    return damage('skill_hold', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "神女遣灵真诀 · 技能伤害"
    return damage('burst', level, level_mode)


def burst_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "神女遣灵真诀 · 持续伤害"
    return damage('burst_tick', level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）；第四段按顺序包含两次伤害。"""
    if n not in range(1, 6):
        raise ValueError('Shenhe normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一次重击；不计算体力消耗。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按仰灵威召将役咒：伤害、五次十秒冰翎、突破四战技与爆发增伤。"""
    return _action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """长按仰灵威召将役咒：伤害、七次十五秒冰翎、突破四普攻重击下落增伤。"""
    return _action('skill_hold', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """神女遣灵真诀：初始伤害、领域减抗、场上角色增益与持续伤害说明。"""
    return _action('burst', level, level_mode)


def cast_field_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """领域的一次持续伤害；调用方确认领域仍存在。"""
    return _action('field_tick', level, level_mode)
