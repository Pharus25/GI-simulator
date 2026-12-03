"""梦见月瑞希：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('cloud', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def normal_attack(n: int, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """梦我梦心 · 普通攻击第 n 段（1～3）。"""
    if n not in range(1, 4):
        raise ValueError('Yumemizuki Mizuki normal attacks have three hits')
    return DEFINITION.damage(f'normal_attack_{n}', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秋沙歌枕巡礼 · 施放时的技能伤害。"""
    return DEFINITION.damage('skill', level, level_mode)


def cloud(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秋沙歌枕巡礼 · 梦浮状态的持续攻击伤害。"""
    return DEFINITION.damage('cloud', level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """安乐秘汤疗法 · 技能伤害。"""
    return DEFINITION.damage('burst', level, level_mode)


def snack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """安乐秘汤疗法 · 梦念冲击波伤害。"""
    return DEFINITION.damage('snack', level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base', **params) -> SkillAction:
    action = DEFINITION.action(key, level, level_mode)
    return action.model_copy(update={'params': params}) if params else action


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base', **params) -> SkillAction:
    """普通攻击第 n 段（1～3），可传 ``travel``。"""
    if n not in range(1, 4):
        raise ValueError('Yumemizuki Mizuki normal attacks have three hits')
    return _action(f'normal_attack_{n}', level, level_mode, **params)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', **params) -> SkillAction:
    """秋沙歌枕巡礼：一次风元素伤害并进入梦浮；可传 ``travel`` / ``skip_ticks``（按帧战斗）。"""
    return _action('skill', level, level_mode, **params)


def cast_skill_cancel(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """梦浮状态下再次施放元素战技：结束梦浮（不造成伤害、不进入冷却）。"""
    return _action('skill_cancel', level, level_mode)


def cast_cloud(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """梦浮状态的一次持续攻击（显式接口）。"""
    return _action('cloud', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base', **params) -> SkillAction:
    """安乐秘汤疗法：风元素范围伤害并召唤小貘；可传 ``pickup=0`` 表示点心不被拾取。"""
    return _action('burst', level, level_mode, **params)


def cast_snack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一枚梦见风名物点心被拾取或自行爆炸（显式接口）。"""
    return _action('snack', level, level_mode)
