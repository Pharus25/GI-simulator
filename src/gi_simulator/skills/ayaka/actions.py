"""神里绫华：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('skill', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "神里流·冰华 · 技能伤害"
    return damage('skill', level, level_mode)


def burst_cut(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "神里流·霜灭 · 切割伤害"
    return damage('burst_cut', level, level_mode)


def burst_bloom(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "神里流·霜灭 · 绽放伤害"
    return damage('burst_bloom', level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）；第四段包含三次伤害。"""
    if n not in range(1, 6):
        raise ValueError('Ayaka normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一次重击（单个敌人时三段剑风）；不计算体力消耗。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_senho(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """神里流·霰步结束：冰元素附着与五秒冰元素附魔；按帧战斗中由冲刺触发。"""
    return _action('senho', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """神里流·冰华：冰元素范围伤害与突破一普攻、重击增伤。"""
    return _action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """神里流·霜灭：放出霜见雪关扉（十九次切割与一次绽放，作为持续效果描述）。"""
    return _action('burst', level, level_mode)


def cast_frostflake_cut(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """霜见雪关扉的一次切割；调用方确认其仍存在。"""
    return _action('frostflake_cut', level, level_mode)


def cast_frostflake_bloom(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """霜见雪关扉持续时间结束时的绽放。"""
    return _action('frostflake_bloom', level, level_mode)
