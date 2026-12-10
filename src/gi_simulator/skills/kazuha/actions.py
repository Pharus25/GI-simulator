"""枫原万叶：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('burst', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）；第三段两次、第五段三次伤害。"""
    if n not in range(1, 6):
        raise ValueError('Kazuha normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """不经由千早振的高空下落攻击（物理）。"""
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按千早振。"""
    return _action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """长按千早振。"""
    return _action('skill_hold', level, level_mode)


def cast_midare_ranzan(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """千早振后的下落攻击·乱岚拨止；突破一吸收元素时附加元素伤害。"""
    return _action('midare_ranzan', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """万叶之一刀：斩击伤害并留下流风秋野。"""
    return _action('burst', level, level_mode)


def cast_field_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """流风秋野的一次持续伤害；调用方确认间隔，等级取施放时的爆发等级。"""
    return _action('field_tick', level, level_mode)
