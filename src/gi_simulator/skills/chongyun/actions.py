"""重云：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 一段伤害"""
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 二段伤害"""
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 三段伤害"""
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 四段伤害"""
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 重击循环伤害"""
    return DEFINITION.damage("charged_attack", level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 重击终结伤害"""
    return DEFINITION.damage("charged_attack_final", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 下坠期间伤害"""
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 低空坠地冲击伤害"""
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灭邪四式 · 高空坠地冲击伤害"""
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灵刃·重华叠霜 · 技能伤害"""
    return DEFINITION.damage("skill", level, level_mode)


def a4_blade(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """追冰剑诀 · 灵刃伤害（100% 战技倍率）"""
    return DEFINITION.damage("a4_blade", level, level_mode)


def burst_blade(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """灵刃·云开星落 · 单柄灵刃伤害"""
    return DEFINITION.damage("burst_blade", level, level_mode)


def c1_blade() -> Skill:
    """一命「释凌咏冰」单道冰之刃（50% 攻击力，无伤害类型）"""
    return DEFINITION.damage("c1_blade", 1, "final")


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    if type(step) is not int or not 1 <= step <= 4:
        raise ValueError("Chongyun normal attack step must be an integer from 1 to 4")
    return DEFINITION.action(f"normal_attack_{step}", level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("charged_attack", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_a4_blade(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("a4_blade", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)
