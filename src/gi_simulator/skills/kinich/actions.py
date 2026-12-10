"""基尼奇：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放悬猎·游骋高狩：不在夜魂加持中时进入加持；在加持中且夜魂值满 20 点时为迴猎贯鳞炮。"""
    return DEFINITION.action('skill', level, level_mode)


def cast_loop_shot(index: int = 1, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """夜魂加持中的环绕射击（两段，产生 3 点夜魂值）；``index`` 为 1 或 2。"""
    return DEFINITION.action(f'loop_shot_{index}', level, level_mode)


def cast_cannon(*, hold: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """迴猎贯鳞炮（需夜魂值满 20 点）。"""
    return DEFINITION.action('cannon_hold' if hold else 'cannon', level, level_mode)


def cast_c6_bounce(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """六命：迴猎贯鳞炮命中后的弹跳（沿用最近一次炮击的突破四与二命增强）。"""
    return DEFINITION.action('c6_bounce', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放向伟大圣龙致意（龙息由调用方用 ``cast_dragon_breath`` 逐次结算）。"""
    return DEFINITION.action('burst', level, level_mode)


def cast_dragon_breath(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('dragon_breath', level, level_mode)
