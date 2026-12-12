"""柯莱：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION
from .models import ColleiInputs


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 瞄准射击（物理）"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 满蓄力瞄准射击（草）"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """祈颂射艺 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_hit(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """拂花偈叶 · 技能伤害"""
    return DEFINITION.damage('skill_hit', level, level_mode)


def burst_explosion(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """猫猫秘宝 · 爆发伤害"""
    return DEFINITION.damage('burst_explosion', level, level_mode)


def burst_leap(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """猫猫秘宝 · 跃动伤害"""
    return DEFINITION.damage('burst_leap', level, level_mode)


def sprout() -> Skill:
    """突破一 · 新叶伤害"""
    return DEFINITION.damage('sprout', 10, 'final')


def c6_mini_cuilein() -> Skill:
    """六命 · 迷你柯里安巴"""
    return DEFINITION.damage('c6_mini_cuilein', 10, 'final')


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_charged_attack(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    hold: int | None = None,
) -> SkillAction:
    action = DEFINITION.action('charged_attack', level, level_mode)
    if hold is not None:
        action = action.model_copy(update={'params': {'hold': hold}})
    return action
