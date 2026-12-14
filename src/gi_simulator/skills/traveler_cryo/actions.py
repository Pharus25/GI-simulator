"""旅行者（冰）：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('skill', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base', **params: int) -> SkillAction:
    action = DEFINITION.action(key, level, level_mode)
    return action.model_copy(update={'params': params}) if params else action


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）。"""
    if n not in range(1, 6):
        raise ValueError('Traveler normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', travel: int | None = None) -> SkillAction:
    """冰雾剑：释放冰元素伤害并凝结栗烈寒星。"""
    params = {} if travel is None else {'travel': travel}
    return _action('skill', level, level_mode, **params)


def cast_crystal_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """栗烈寒星发射的一枚冰晶。"""
    return _action('crystal_tick', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base', travel: int | None = None) -> SkillAction:
    """聚冰成锋：消耗全部寒辉发射投矛；辉映时造成直接星烁反应伤害。"""
    params = {} if travel is None else {'travel': travel}
    return _action('burst', level, level_mode, **params)
