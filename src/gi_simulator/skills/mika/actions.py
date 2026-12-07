"""米卡：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 三段伤害"
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 四段伤害 [param4]"
    return DEFINITION.damage("normal_attack_4_hit_1", level, level_mode)


def normal_attack_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 四段伤害 [param5]"
    return DEFINITION.damage("normal_attack_4_hit_2", level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 五段伤害"
    return DEFINITION.damage("normal_attack_5", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 重击伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 低空/高空坠地冲击伤害 [param10]"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "西风枪术·镝传 · 低空/高空坠地冲击伤害 [param11]"
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_flowfrost_arrow(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "星霜的流旋 · 霜流矢伤害"
    return DEFINITION.damage("skill_flowfrost_arrow", level, level_mode)


def skill_rimestar_flare(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "星霜的流旋 · 冰星信标伤害"
    return DEFINITION.damage("skill_rimestar_flare", level, level_mode)


def skill_rimestar_shard(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "星霜的流旋 · 冰星破片伤害"
    return DEFINITION.damage("skill_rimestar_shard", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("skill_hold", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_eagleplume_heal(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("eagleplume_heal", level, level_mode)
