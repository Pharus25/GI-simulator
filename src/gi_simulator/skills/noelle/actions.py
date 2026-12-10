"""诺艾尔：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 三段伤害"
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 四段伤害"
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 重击循环伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 重击终结伤害"
    return DEFINITION.damage("charged_attack_final", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 低空坠地冲击伤害"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "西风剑术·女仆 · 高空坠地冲击伤害"
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_damage(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "护心铠 · 技能伤害"
    return DEFINITION.damage("skill", level, level_mode)


def c4_shield_explode() -> Skill:
    "护心铠 · 之后会扫干净的（四命爆炸）"
    return DEFINITION.damage("c4_shield_explode")


def burst_damage(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "大扫除 · 爆发伤害"
    return DEFINITION.damage("burst", level, level_mode)


def burst_skill_damage(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "大扫除 · 技能伤害"
    return DEFINITION.damage("burst_skill", level, level_mode)


def cast_charged_attack(
    *,
    level: int = 10,
    level_mode: LevelMode = "base",
    final: int | None = None,
    no_limit: int | None = None,
) -> SkillAction:
    params = {}
    if final is not None:
        params["final"] = final
    if no_limit is not None:
        params["no_limit"] = no_limit
    return DEFINITION.action("charged_attack", level, level_mode).model_copy(update={"params": params})


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base", extend: int | None = None) -> SkillAction:
    params = {} if extend is None else {"extend": extend}
    return DEFINITION.action("burst", level, level_mode).model_copy(update={"params": params})
