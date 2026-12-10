"""丽莎：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 三段伤害"
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 四段伤害"
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 重击伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 低空坠地冲击伤害"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "指尖雷暴 · 高空坠地冲击伤害"
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_press(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "苍雷 · 点按伤害"
    return DEFINITION.damage("skill_press", level, level_mode)


def skill_hold_0(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "苍雷 · 无引雷长按伤害"
    return DEFINITION.damage("skill_hold_0", level, level_mode)


def skill_hold_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "苍雷 · 一层引雷长按伤害"
    return DEFINITION.damage("skill_hold_1", level, level_mode)


def skill_hold_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "苍雷 · 二层引雷长按伤害"
    return DEFINITION.damage("skill_hold_2", level, level_mode)


def skill_hold_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "苍雷 · 三层引雷长按伤害"
    return DEFINITION.damage("skill_hold_3", level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "蔷薇的雷光 · 初始伤害"
    return DEFINITION.damage("burst_initial", level, level_mode)


def discharge_tick(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "蔷薇的雷光 · 放电伤害"
    return DEFINITION.damage("discharge_tick", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base", hold: bool = False) -> SkillAction:
    return DEFINITION.action("skill_hold" if hold else "skill", level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill_hold", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_discharge_tick(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("discharge_tick", level, level_mode)
