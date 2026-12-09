"""凝光：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import BURST_BASE_JADES, BURST_SCREEN_JADES, DEFAULT_BURST_TRAVEL, DEFINITION


def normal_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """千金掷 · 普通攻击伤害（单枚宝石）"""
    return DEFINITION.damage("normal_attack", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """千金掷 · 重击伤害"""
    return DEFINITION.damage("charged_attack", level, level_mode)


def star_jade(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """千金掷 · 星璇伤害（重击伤害类型）"""
    return DEFINITION.damage("star_jade", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """千金掷 · 下坠期间伤害"""
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """千金掷 · 低空坠地冲击伤害"""
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """千金掷 · 高空坠地冲击伤害"""
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """璇玑屏 · 技能伤害"""
    return DEFINITION.damage("skill", level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """天权崩玉 · 宝石伤害"""
    return DEFINITION.damage("burst", level, level_mode)


def screen_gem(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """天权崩玉 · 璇玑屏协同宝石伤害"""
    return DEFINITION.damage("screen_gem", level, level_mode)


def cast_normal_attack(*, travel: int = 10, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("normal_attack_1", level, level_mode).model_copy(update={"params": {"travel": travel}})


def cast_charged_attack(*, travel: int = 10, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("charged_attack", level, level_mode).model_copy(update={"params": {"travel": travel}})


def cast_skill(*, noscreen: int = 0, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode).model_copy(update={"params": {"noscreen": noscreen}})


def cast_burst(
    *,
    jade: int = BURST_BASE_JADES,
    screen: int = BURST_SCREEN_JADES,
    travel: int = DEFAULT_BURST_TRAVEL,
    level: int = 10,
    level_mode: LevelMode = "base",
) -> SkillAction:
    return DEFINITION.action("burst", level, level_mode).model_copy(
        update={"params": {"jade": jade, "screen": screen, "travel": travel}}
    )


def cast_screen_gem(
    *,
    screen: int = BURST_SCREEN_JADES,
    travel: int = DEFAULT_BURST_TRAVEL,
    level: int = 10,
    level_mode: LevelMode = "base",
) -> SkillAction:
    """璇玑屏碎裂协同发射的额外宝石（不以 burst 前缀命名，避免重复触发爆发施放装备）。"""
    return DEFINITION.action("screen_gem", level, level_mode).model_copy(
        update={"params": {"screen": screen, "travel": travel}}
    )
