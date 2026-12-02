"""刻晴：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('skill_slash', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）。"""
    if n not in range(1, 6):
        raise ValueError('Keqing normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """重击两段；若场上存在雷楔，同时清除雷楔并触发两段雷暴连斩。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """星斗归位：无雷楔时投出雷楔，存在雷楔时自动结算再次施放斩击。"""
    return _action('skill', level, level_mode)


def cast_skill_recast(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """星斗归位·再次施放（需场上存在雷楔）。"""
    return _action('skill_recast', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """天街巡游：初始斩击 + 8 段连斩 + 最后一击，同时触发突破四。"""
    return _action('burst', level, level_mode)
