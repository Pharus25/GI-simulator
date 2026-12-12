"""菲米尼：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 三段伤害"
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 四段伤害"
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 重击循环伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 重击终结伤害"
    return DEFINITION.damage("charged_attack_final", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 低空坠地冲击伤害"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "洑流剑 · 高空坠地冲击伤害"
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_upward_thrust(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 上挑攻击伤害"
    return DEFINITION.damage("skill_upward_thrust", level, level_mode)


def skill_spiritbreath_thorn(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 灵息之刺伤害"
    return DEFINITION.damage("skill_spiritbreath_thorn", level, level_mode)


def skill_frost(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 霜寒伤害"
    return DEFINITION.damage("skill_frost", level, level_mode)


def skill_pressure_lv0_cryo(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 零阶高压粉碎伤害"
    return DEFINITION.damage("skill_pressure_lv0_cryo", level, level_mode)


def skill_pressure_lv1_cryo(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 一阶高压粉碎伤害（冰）"
    return DEFINITION.damage("skill_pressure_lv1_cryo", level, level_mode)


def skill_pressure_lv1_phys(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 一阶高压粉碎伤害（物理）"
    return DEFINITION.damage("skill_pressure_lv1_phys", level, level_mode)


def skill_pressure_lv2_cryo(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 二阶高压粉碎伤害（冰）"
    return DEFINITION.damage("skill_pressure_lv2_cryo", level, level_mode)


def skill_pressure_lv2_phys(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 二阶高压粉碎伤害（物理）"
    return DEFINITION.damage("skill_pressure_lv2_phys", level, level_mode)


def skill_pressure_lv3_cryo(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 三阶高压粉碎伤害（冰）"
    return DEFINITION.damage("skill_pressure_lv3_cryo", level, level_mode)


def skill_pressure_lv3_phys(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 三阶高压粉碎伤害（物理）"
    return DEFINITION.damage("skill_pressure_lv3_phys", level, level_mode)


def skill_pressure_lv4_phys(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "浮冰增压 · 四阶高压粉碎伤害"
    return DEFINITION.damage("skill_pressure_lv4_phys", level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "猎影潜袭 · 技能伤害"
    return DEFINITION.damage("burst", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_shattering_pressure(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("shattering_pressure", level, level_mode)


def cast_pers_frost(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("pers_frost", level, level_mode)


def cast_spiritbreath_thorn(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("spiritbreath_thorn", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)
