"""哥伦比娅：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, LUNAR_TYPES


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """普攻、重击、战技、引力涟漪与爆发的单段伤害（不含直接月曜标记）。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key, level, level_mode):
    return DEFINITION.action(key, level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('skill', level, level_mode)


def cast_ripple_tick(*, level: int = 10, level_mode: LevelMode = 'final') -> SkillAction:
    """引力涟漪的一次持续伤害（后台周期动作）。"""
    return _action('ripple_tick', level, level_mode)


def cast_interference(kind: str) -> SkillAction:
    """引力干涉：``kind`` 为 lc（月感电）、lb（月绽放）或 lcr（月结晶）；按施放战技时的等级计算。"""
    if kind not in LUNAR_TYPES:
        raise ValueError(f'Unknown Gravity Interference type: {kind}')
    return _action(f'gravity_{kind}', 10, 'final')


def cast_moondew(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """月露涤荡（拥有草露时的重击）；调用方确认已消耗一枚草露。"""
    return _action('charged_moondew', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('burst', level, level_mode)
