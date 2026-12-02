"""钟离：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base', nostele: bool = False) -> SkillAction:
    """长按；``nostele=True`` 不创造新岩脊（gcsim ``skill[hold_nostele=1]``）。"""
    action = DEFINITION.action('skill_hold', level, level_mode)
    return action.model_copy(update={'params': {'nostele': 1}}) if nostele else action


def cast_resonance(slot: int = 0) -> SkillAction:
    return DEFINITION.action('resonance' if slot == 0 else 'resonance_2', 10, 'final')


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
