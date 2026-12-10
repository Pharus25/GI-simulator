"""爱诺：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """普攻、重击、战技两段与水弹的单段伤害。"""
    return DEFINITION.damage(key, level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_bullet(*, gleam: bool = False, level: int = 10, level_mode: LevelMode = 'final') -> SkillAction:
    """冷静一下鸭的一发水弹（后台周期动作）；``gleam=True`` 为满辉强化后的水弹（附着计时不同）。"""
    return DEFINITION.action('gleam_bullet_tick' if gleam else 'bullet_tick', level, level_mode)
