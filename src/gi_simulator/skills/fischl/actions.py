"""菲谢尔：单段伤害与完整施放的动作入口。"""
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


def cast_oz_tick() -> SkillAction:
    """奥兹的一次攻击（使用召唤时的战技等级）。"""
    return DEFINITION.action('oz_tick', 10, 'final')


def cast_oz_summon(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """至夜幻现结束时召唤奥兹。"""
    return DEFINITION.action('oz_summon', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
