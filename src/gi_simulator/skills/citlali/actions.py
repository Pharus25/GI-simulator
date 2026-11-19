"""茜特菈莉：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('frostfall', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～3）。"""
    if n not in (1, 2, 3):
        raise ValueError('Citlali normal attacks have three hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一次重击；不计算体力与燃素消耗。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """霜昼黑星：黑曜星魔伤害、伊兹帕帕与夜魂加持、白曜护盾；一命刷新星刃，六命转换夜魂值。"""
    return _action('skill', level, level_mode)


def cast_frostfall_tick() -> SkillAction:
    """白燧状态下的一次霜陨风暴；调用方确认间隔，等级取召唤时的战技等级。"""
    return _action('frostfall_tick', 10)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """诸曜饬令：冰风暴伤害并恢复夜魂值；命中后返回宿灵之髑追击。"""
    return _action('burst', level, level_mode)
