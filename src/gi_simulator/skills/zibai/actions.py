"""兹白：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """普攻、月转时隙普攻 / 重击、灵驹飞踏与爆发各段的单段伤害（不含直接月结晶标记）。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key, level, level_mode):
    return DEFINITION.action(key, level, level_mode)


def cast_normal(index: int, *, phase: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """第 ``index`` 段普攻；``phase=True`` 为月转时隙的普攻（按元素战技等级计算）。"""
    return _action(f"{'phase_' if phase else ''}normal_attack_{index}", level, level_mode)


def cast_charged(*, phase: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('phase_charged_attack' if phase else 'charged_attack', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """天地忽然身：进入月转时隙。"""
    return _action('skill', level, level_mode)


def cast_stride(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """月转时隙中的特殊元素战技灵驹飞踏（消耗 70 点时隙浮光）。"""
    return _action('skill_stride', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('burst', level, level_mode)
