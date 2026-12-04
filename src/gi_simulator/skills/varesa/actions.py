"""瓦雷莎：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 三段伤害"
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 重击伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 低空坠地冲击伤害"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 高空坠地冲击伤害"
    return DEFINITION.damage("high_plunge", level, level_mode)


def fiery_normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 炽热激情状态一段伤害"
    return DEFINITION.damage("fiery_normal_attack_1", level, level_mode)


def fiery_normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 炽热激情状态二段伤害"
    return DEFINITION.damage("fiery_normal_attack_2", level, level_mode)


def fiery_normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 炽热激情状态三段伤害"
    return DEFINITION.damage("fiery_normal_attack_3", level, level_mode)


def fiery_charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 炽热激情状态重击伤害"
    return DEFINITION.damage("fiery_charged_attack", level, level_mode)


def fiery_plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 炽热激情状态下坠期间伤害"
    return DEFINITION.damage("fiery_plunge_collision", level, level_mode)


def fiery_low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 炽热激情状态低空坠地冲击伤害"
    return DEFINITION.damage("fiery_low_plunge", level, level_mode)


def fiery_high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "角力搏摔 · 炽热激情状态高空坠地冲击伤害"
    return DEFINITION.damage("fiery_high_plunge", level, level_mode)


def skill_rush(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "夜虹逐跃 · 突进伤害"
    return DEFINITION.damage("skill_rush", level, level_mode)


def fiery_skill_rush(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "夜虹逐跃 · 炽热激情状态突进伤害"
    return DEFINITION.damage("fiery_skill_rush", level, level_mode)


def burst_kick(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "闪烈降临！ · 飞踢伤害"
    return DEFINITION.damage("burst_kick", level, level_mode)


def fiery_burst_kick(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "闪烈降临！ · 炽热激情状态飞踢伤害"
    return DEFINITION.damage("fiery_burst_kick", level, level_mode)


def burst_kablam(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    "闪烈降临！ · 「大火山崩落」伤害"
    return DEFINITION.damage("burst_kablam", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_fiery_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("fiery_skill", level, level_mode)


def cast_fiery_skill_free(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("fiery_skill_free", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_fiery_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("fiery_burst", level, level_mode)


def cast_burst_kablam(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst_kablam", level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("charged_attack", level, level_mode)


def cast_fiery_charged_attack(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("fiery_charged_attack", level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = "base", collision: bool = False) -> SkillAction:
    return DEFINITION.action("low_plunge", level, level_mode).model_copy(update={"params": {"collision": int(collision)}})


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = "base", collision: bool = False) -> SkillAction:
    return DEFINITION.action("high_plunge", level, level_mode).model_copy(update={"params": {"collision": int(collision)}})


def cast_fiery_low_plunge(*, level: int = 10, level_mode: LevelMode = "base", collision: bool = False) -> SkillAction:
    return DEFINITION.action("fiery_low_plunge", level, level_mode).model_copy(update={"params": {"collision": int(collision)}})


def cast_fiery_high_plunge(*, level: int = 10, level_mode: LevelMode = "base", collision: bool = False) -> SkillAction:
    return DEFINITION.action("fiery_high_plunge", level, level_mode).model_copy(update={"params": {"collision": int(collision)}})
