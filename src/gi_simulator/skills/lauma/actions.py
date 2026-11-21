"""菈乌玛：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """普攻、唤灵之祷、战技各段与霜林圣域的单段伤害（不含直接月绽放标记）。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key, level, level_mode):
    return DEFINITION.action(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action(f'normal_attack_{index}', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按元素战技。"""
    return _action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """长按元素战技；显式接口须在 character_inputs 中提供 LaumaInputs(dew=...)。"""
    return _action('skill_hold', level, level_mode)


def cast_sanctuary_tick(*, level: int = 10, level_mode: LevelMode = 'final') -> SkillAction:
    """霜林圣域的一次攻击（后台周期动作）。"""
    return _action('sanctuary_tick', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('burst', level, level_mode)


def cast_c1_heal() -> SkillAction:
    """一命生之纺线的一次治疗（月绽放触发；按帧战斗自动执行）。"""
    return _action('c1_heal', 10, 'final')
