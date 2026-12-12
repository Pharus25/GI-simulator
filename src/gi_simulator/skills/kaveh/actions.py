"""卡维：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 一段伤害"""
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 二段伤害"""
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 三段伤害"""
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 四段伤害"""
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 重击循环伤害"""
    return DEFINITION.damage("charged_attack", level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 重击终结伤害"""
    return DEFINITION.damage("charged_attack_final", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 下坠期间伤害"""
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 低空坠地冲击伤害"""
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """旋规设矩 · 高空坠地冲击伤害"""
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_scan(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """画则巧施 · 技能伤害"""
    return DEFINITION.damage("skill_scan", level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """繁绘隅穹 · 技能伤害"""
    return DEFINITION.damage("burst_initial", level, level_mode)


def light() -> Skill:
    """天园的理想 · 天园之光（六命，固定倍率）"""
    return DEFINITION.damage("light")


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_light() -> SkillAction:
    """六命天园之光。"""
    return DEFINITION.action("light")
