"""那维莱特：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_judgment(*, ticks: int | None = None, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """衡平推裁；``ticks`` 只结算前 N 次（按帧战斗中写作 ``charged_attack[ticks=N]``）。"""
    action = DEFINITION.action('charged_attack', level, level_mode)
    return action if ticks is None else action.model_copy(update={'params': {'ticks': ticks}})


def cast_short_charged(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack_short', level, level_mode)


def cast_drain() -> SkillAction:
    return DEFINITION.action('judgment_drain', 10, 'final')


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
