"""雷泽：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack_spin(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 重击循环伤害"""
    return DEFINITION.damage('charged_attack_spin', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 重击终结伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """钢脊 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_press(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """利爪与苍雷 · 点按技能伤害"""
    return DEFINITION.damage('skill_press', level, level_mode)


def skill_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """利爪与苍雷 · 长按技能伤害"""
    return DEFINITION.damage('skill_hold', level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """雷牙 · 爆发伤害"""
    return DEFINITION.damage('burst_initial', level, level_mode)


def wolf_companion(*, normal_multiplier: float, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """雷牙 · 狼魂协同伤害（按对应普攻倍率 × 狼魂比例计算）。"""
    base = DEFINITION.damage('wolf_companion', level, level_mode)
    return base.model_copy(update={'multiplier': base.multiplier * normal_multiplier})


def c6_lightning() -> Skill:
    """天狼 · 落雷伤害"""
    return DEFINITION.damage('c6_lightning')


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: int = 0) -> SkillAction:
    action = DEFINITION.action('skill', level, level_mode)
    return action.model_copy(update={'params': {'hold': hold}}) if hold else action


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
