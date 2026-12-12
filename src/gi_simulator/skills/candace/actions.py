"""坎蒂丝：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 三段伤害（第一击）"
    return DEFINITION.damage("normal_attack_3_hit_1", level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 三段伤害（第二击）"
    return DEFINITION.damage("normal_attack_3_hit_2", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 四段伤害"
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 重击伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 低空坠地冲击伤害"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "流耀枪术·守势 · 高空坠地冲击伤害"
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_tap(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "圣仪·苍鹭庇卫 · 基础伤害"
    return DEFINITION.damage("skill_tap", level, level_mode)


def skill_charged(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "圣仪·苍鹭庇卫 · 蓄力完成伤害"
    return DEFINITION.damage("skill_charged", level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "圣仪·灰鸰衒潮 · 技能伤害"
    return DEFINITION.damage("burst_initial", level, level_mode)


def wave(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "圣仪·灰鸰衒潮 · 水波冲击伤害"
    return DEFINITION.damage("wave", level, level_mode)


def overflow() -> Skill:
    "衍溢的汐潮 · 衍潮冲击（六命，固定倍率）"
    return DEFINITION.damage("overflow")


def cast_skill(*, hold: bool = False, perfect: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按或长按战技；``perfect`` 为长按期间受到攻击、立即完成蓄力（突破一）。"""
    if not hold:
        if perfect:
            raise ValueError("perfect requires hold=True")
        return DEFINITION.action("skill", level, level_mode)
    action = DEFINITION.action("skill_hold", level, level_mode)
    return action.model_copy(update={"params": {"perfect": 1}}) if perfect else action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_wave(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """赤冕祝祷期间角色登场时的水波冲击。"""
    return DEFINITION.action("wave", level, level_mode)


def cast_overflow() -> SkillAction:
    """六命衍潮冲击。"""
    return DEFINITION.action("overflow")
