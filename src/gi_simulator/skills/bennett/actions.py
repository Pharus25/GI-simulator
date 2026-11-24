"""班尼特：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('skill_press', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）。"""
    if n not in range(1, 6):
        raise ValueError('Bennett normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一次重击（两剑）；不计算体力消耗。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按热情过载。"""
    return _action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一段蓄力的热情过载（两次伤害）。"""
    return _action('skill_hold', level, level_mode)


def cast_skill_hold_2(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """二段蓄力的热情过载（两次伤害与最后的爆炸）。"""
    return _action('skill_hold_2', level, level_mode)


def cast_skill_hold_c4(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """四命：一段蓄力的第二段攻击中进行普通攻击，额外施放追击（需要四命）。"""
    return _action('skill_hold_c4', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """美妙旅程：火元素伤害并生成鼓舞领域（判定作为持续效果描述）。"""
    return _action('burst', level, level_mode)


def cast_field_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """鼓舞领域的一次判定；调用方确认领域仍存在、当前场上角色在领域内。"""
    return _action('field_tick', level, level_mode)
