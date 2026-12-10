"""娜维娅：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_skill(*, hold: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放典仪式晶火：消耗全部裂晶弹片射击（显式接口不吸取晶片；流涌之刃由调用方用 ``cast_arkhe`` 结算）。"""
    return DEFINITION.action('skill_hold' if hold else 'skill', level, level_mode)


def cast_arkhe(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """流涌之刃：调用者确认射击时冷却已就绪；沿用最近一次射击消耗的裂晶弹片。"""
    return DEFINITION.action('arkhe', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放如霰澄天的鸣礼：金花礼炮伤害（支援炮击由调用方用 ``cast_cannon`` 逐次结算）。"""
    return DEFINITION.action('burst', level, level_mode)


def cast_cannon(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一次支援炮击。"""
    return DEFINITION.action('cannon', level, level_mode)
