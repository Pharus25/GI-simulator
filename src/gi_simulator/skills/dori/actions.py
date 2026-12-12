"""多莉：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 一段伤害"""
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2_hit_1(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 二段伤害（第一击）"""
    return DEFINITION.damage("normal_attack_2_hit_1", level, level_mode)


def normal_attack_2_hit_2(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 二段伤害（第二击）"""
    return DEFINITION.damage("normal_attack_2_hit_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 三段伤害"""
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 重击循环伤害"""
    return DEFINITION.damage("charged_attack", level, level_mode)


def charged_attack_final(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 重击终结伤害"""
    return DEFINITION.damage("charged_attack_final", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 下坠期间伤害"""
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 低空坠地冲击伤害"""
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """妙显剑舞·改 · 高空坠地冲击伤害"""
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_shot(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """镇灵之灯·烦恼解决炮 · 断除烦恼炮伤害"""
    return DEFINITION.damage("skill_shot", level, level_mode)


def skill_after_sales(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """镇灵之灯·烦恼解决炮 · 售后服务弹伤害"""
    return DEFINITION.damage("skill_after_sales", level, level_mode)


def burst_connector(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """卡萨扎莱宫的无微不至 · 连接伤害"""
    return DEFINITION.damage("burst_connector", level, level_mode)


def c2_jinni_toop(*, level: int | None = None, level_mode: LevelMode = "base") -> Skill:
    """特许经营 · 镇灵炮伤害"""
    return DEFINITION.damage("c2_jinni_toop", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_after_sales(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("after_sales_round", level, level_mode)


def cast_burst_connector(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("jinni_connector", level, level_mode)


def cast_c2_jinni_toop(*, level: int = 10, level_mode: LevelMode = "base") -> SkillAction:
    return DEFINITION.action("c2_jinni_toop", level, level_mode)
