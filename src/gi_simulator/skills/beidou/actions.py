"""北斗：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, SKILL_MAX_COUNTER, SKILL_NAME


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 一段伤害"""
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 二段伤害"""
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 三段伤害"""
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 四段伤害"""
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 五段伤害"""
    return DEFINITION.damage("normal_attack_5", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 重击循环伤害"""
    return DEFINITION.damage("charged_attack", level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 重击终结伤害"""
    return DEFINITION.damage("charged_attack_final", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 下坠期间伤害"""
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 低空坠地冲击伤害"""
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """征涛 · 高空坠地冲击伤害"""
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_base(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """捉浪 · 基础伤害（受击 0 次）"""
    return DEFINITION.damage("skill_base", level, level_mode)


def skill_damage(
    *,
    counter: int = 0,
    level: int | None = None,
    level_mode: LevelMode = "base",
    constellation: int = 0,
) -> Skill:
    """捉浪单段伤害（counter=0/1/2 表示受击次数）。"""
    if type(counter) is not int or not 0 <= counter <= SKILL_MAX_COUNTER:
        raise ValueError(f"Beidou skill counter must be 0, 1, or 2, got {counter!r}")
    if counter == 0:
        return skill_base(level=level, level_mode=level_mode)
    base_level = 10 if level is None else level
    final_level = DEFINITION.talent_level("combat2", base_level, constellation, level_mode)
    base_ratio = DEFINITION.named_parameter("skill_base", final_level)
    bonus_ratio = DEFINITION.named_parameter("skill_hit_bonus", final_level)
    return Skill(
        name=f"{SKILL_NAME}（受击 {counter} 次）",
        multiplier=(base_ratio + counter * bonus_ratio) * 100.0,
        element="electro",
        scaling_stat="attack",
        damage_type="skill",
    )


def burst_initial(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """斫雷 · 技能伤害"""
    return DEFINITION.damage("burst_initial", level, level_mode)


def lightning(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """斫雷 · 闪雷伤害"""
    return DEFINITION.damage("lightning", level, level_mode)


def c4_electro() -> Skill:
    """四命「牵星觅乡岸」额外雷元素伤害（20% 攻击力，无攻击类型）"""
    return DEFINITION.damage("c4_electro", 1, "final")


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    if type(step) is not int or not 1 <= step <= 5:
        raise ValueError("Beidou normal attack step must be an integer from 1 to 5")
    return DEFINITION.action(f"normal_attack_{step}", level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("charged_attack", level, level_mode)


def cast_skill(*, counter: int = 0, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    if type(counter) is not int or not 0 <= counter <= SKILL_MAX_COUNTER:
        raise ValueError(f"Beidou skill counter must be 0, 1, or 2, got {counter!r}")
    action = DEFINITION.action("skill", level, level_mode)
    return action.model_copy(update={"params": {"counter": counter}})


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_lightning(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("lightning", level, level_mode)
