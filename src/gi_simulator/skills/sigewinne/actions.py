"""希格雯：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 三段伤害。"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 瞄准射击（物理）。"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 满蓄力瞄准射击（水元素）。"""
    return DEFINITION.damage('charged_attack_1', level, level_mode)


def mini_stration_bubble(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """靶向治疗 · 小小关心气泡伤害。"""
    return DEFINITION.damage('mini_stration_bubble', level, level_mode)


def bubblebalm(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """弹跳水疗法 · 激愈水球伤害。"""
    return DEFINITION.damage('bubblebalm', level, level_mode)


def surging_blade(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """弹跳水疗法 · 流涌之刃伤害。"""
    return DEFINITION.damage('surging_blade', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """过饱和心意注射 · 技能伤害。"""
    return DEFINITION.damage('burst', level, level_mode)


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = 'base',
                       travel: int | None = None) -> SkillAction:
    if step not in (1, 2, 3):
        raise ValueError(f'Sigewinne normal attack step must be 1..3, got {step!r}')
    action = DEFINITION.action(f'normal_attack_{step}', level, level_mode)
    if travel is not None:
        action.params['travel'] = travel
    return action


def cast_aimed_shot(*, level: int = 10, level_mode: LevelMode = 'base',
                    travel: int | None = None) -> SkillAction:
    action = DEFINITION.action('aimed_shot', level, level_mode)
    if travel is not None:
        action.params['travel'] = travel
    return action


def cast_charged_attack_1(*, level: int = 10, level_mode: LevelMode = 'base',
                          travel: int | None = None) -> SkillAction:
    action = DEFINITION.action('charged_attack_1', level, level_mode)
    if travel is not None:
        action.params['travel'] = travel
    return action


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base',
                        hold: int | None = None, travel: int | None = None,
                        weakspot: int | None = None) -> SkillAction:
    action = DEFINITION.action('charged_attack', level, level_mode)
    if hold is not None:
        action.params['hold'] = hold
    if travel is not None:
        action.params['travel'] = travel
    if weakspot is not None:
        action.params['weakspot'] = weakspot
    return action


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base',
               hold: int | None = None) -> SkillAction:
    action = DEFINITION.action('skill', level, level_mode)
    if hold is not None:
        action.params['hold'] = hold
    return action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base',
               ticks: int | None = None) -> SkillAction:
    action = DEFINITION.action('burst', level, level_mode)
    if ticks is not None:
        action.params['ticks'] = ticks
    return action
