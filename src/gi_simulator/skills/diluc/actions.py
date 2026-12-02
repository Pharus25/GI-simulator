"""迪卢克：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('burst_dot', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base', **params: int) -> SkillAction:
    action = DEFINITION.action(key, level, level_mode)
    return action.model_copy(update={'params': params}) if params else action


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～4）。"""
    if n not in range(1, 5):
        raise ValueError('Diluc normal attacks have four hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """重击终结挥砍。"""
    return _action('charged_attack', level, level_mode)


def cast_charged_spin(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """重击的一次旋转循环伤害。"""
    return _action('charged_spin', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """逆焰之刃：按 ``DilucState.skill_stage`` 结算当前段（连续施放窗口到期用 ``expire_diluc(request, 'skill_window')``）。"""
    return _action('skill', level, level_mode)


def cast_burst(*, dot: int | None = None, explosion: bool | None = None, level: int = 10,
               level_mode: LevelMode = 'base') -> SkillAction:
    """黎明：斩击、``dot`` 次持续伤害（默认 4）与爆裂伤害（``explosion``，默认不命中），并获得火元素附魔。"""
    params = {**({'dot': dot} if dot is not None else {}), **({'explosion': int(explosion)} if explosion is not None else {})}
    return _action('burst', level, level_mode, **params)
