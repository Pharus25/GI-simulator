"""伊安珊：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 三段伤害"
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 重击伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def swift_stormflight(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 雷霆飞缒伤害"
    return DEFINITION.damage("swift_stormflight", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 低空坠地冲击伤害"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "负重锥击 · 高空坠地冲击伤害"
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_rush(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "电掣雷驰 · 技能伤害"
    return DEFINITION.damage("skill_rush", level, level_mode)


def burst_principles(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "力的三原理 · 技能伤害"
    return DEFINITION.damage("burst_principles", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_swift_stormflight(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("swift_stormflight", level, level_mode)
