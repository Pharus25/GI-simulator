"""菲林斯：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """普攻、幽焰显迹普攻、北国枪阵与爆发各段的单段伤害（不含直接月感电标记）。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key, level, level_mode):
    return DEFINITION.action(key, level, level_mode)


def cast_normal(index: int, *, flame: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """第 ``index`` 段普攻；``flame=True`` 为幽焰显迹模式的普攻（按进入模式时的战技等级计算）。"""
    return _action(f"{'flame_' if flame else ''}normal_attack_{index}", level, level_mode)


def cast_charged(*, flame: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('flame_charged_attack' if flame else 'charged_attack', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """古律·孤灯遗秘：进入幽焰显迹。"""
    return _action('skill', level, level_mode)


def cast_spearstorm(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """幽焰显迹期间的特殊元素战技北国枪阵。"""
    return _action('skill_spearstorm', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('burst', level, level_mode)


def cast_symphony(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """北国枪阵后六秒内的特殊元素爆发雷霆交响。"""
    return _action('burst_symphony', level, level_mode)
