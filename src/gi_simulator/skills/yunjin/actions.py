"""云堇：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, SKILL_MAX_HOLD


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 三段伤害第一击"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 三段伤害第二击"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 四段伤害第一击"""
    return DEFINITION.damage('normal_attack_4_hit_1', level, level_mode)


def normal_attack_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 四段伤害第二击"""
    return DEFINITION.damage('normal_attack_4_hit_2', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂云出手 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_press(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """旋云开相 · 点按伤害"""
    return DEFINITION.damage('skill_press', level, level_mode)


def skill_charge_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """旋云开相 · 一段蓄力伤害"""
    return DEFINITION.damage('skill_charge_1', level, level_mode)


def skill_charge_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """旋云开相 · 二段蓄力伤害"""
    return DEFINITION.damage('skill_charge_2', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """破嶂见旌仪 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if type(step) is not int or not 1 <= step <= 5:
        raise ValueError('Yunjin normal attack step must be an integer from 1 to 5')
    return DEFINITION.action(f'normal_attack_{step}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode)


def cast_skill(*, hold: int = 0, perfect: int = 0, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if type(hold) is not int or not 0 <= hold <= SKILL_MAX_HOLD:
        raise ValueError(f'Yunjin skill hold must be 0, 1, or 2, got {hold!r}')
    if type(perfect) is not int or perfect not in (0, 1):
        raise ValueError(f'Yunjin skill perfect must be 0 or 1, got {perfect!r}')
    action = DEFINITION.action('skill', level, level_mode)
    return action.model_copy(update={'params': {'hold': hold, 'perfect': perfect}})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
