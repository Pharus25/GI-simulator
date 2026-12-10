"""烟绯：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """火漆制印 · 一段伤害"""
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """火漆制印 · 二段伤害"""
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """火漆制印 · 三段伤害"""
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def charged_attack(seals: int = 0, *, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """火漆制印 · 重击伤害（按 0~4 枚丹火印）"""
    if not 0 <= seals <= 4:
        raise ValueError(f"Yanfei charged attack seals must be in 0..4, got {seals}")
    return DEFINITION.damage(f"charged_attack_{seals}", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """火漆制印 · 下坠期间伤害"""
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """火漆制印 · 低空坠地冲击伤害"""
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """火漆制印 · 高空坠地冲击伤害"""
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_damage(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """丹书立约 · 技能伤害"""
    return DEFINITION.damage("skill", level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """凭此结契 · 技能伤害"""
    return DEFINITION.damage("burst", level, level_mode)


def a4_blazing_eye() -> Skill:
    """法兽灼眼 · 额外火元素范围伤害"""
    return DEFINITION.damage("a4_blazing_eye", 1, "final")


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = "base", travel: int | None = None) -> SkillAction:
    if step not in (1, 2, 3):
        raise ValueError(f"Yanfei normal attack step must be 1..3, got {step}")
    action = DEFINITION.action(f"normal_attack_{step}", level, level_mode)
    if travel is not None:
        return action.model_copy(update={"params": {"travel": travel}})
    return action


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("charged_attack", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)
