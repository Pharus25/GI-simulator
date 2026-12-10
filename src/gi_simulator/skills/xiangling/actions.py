"""香菱：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('guoba', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）；第三段两次、第四段四次伤害。"""
    if n not in range(1, 6):
        raise ValueError('Xiangling normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """锅巴出击：唤出锅巴（喷火作为持续效果描述）。"""
    return _action('skill', level, level_mode)


def cast_guoba_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """锅巴的一次喷火；调用方确认锅巴仍在场。"""
    return _action('guoba_tick', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """旋火轮：三段挥舞伤害，旋火轮作为持续效果描述。"""
    return _action('burst', level, level_mode)


def cast_pyronado_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """旋火轮的一次伤害；调用方确认旋火轮仍存在。"""
    return _action('pyronado_tick', level, level_mode)
