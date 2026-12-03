"""提纳里：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

NORMAL_KEYS = {
    1: ('normal_attack_1',),
    2: ('normal_attack_2',),
    3: ('normal_attack_3_hit_1', 'normal_attack_3_hit_2'),
    4: ('normal_attack_4',),
}


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 三段第一箭伤害。"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 三段第二箭伤害。"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 四段伤害。"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def aimed_shot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 瞄准射击（物理）。"""
    return DEFINITION.damage('aimed_shot', level, level_mode)


def charged_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 一段蓄力瞄准射击（草元素）。"""
    return DEFINITION.damage('charged_attack_1', level, level_mode)


def wreath_arrow(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 花筥箭伤害（二段蓄力）。"""
    return DEFINITION.damage('wreath_arrow', level, level_mode)


def clusterbloom_arrow(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 藏蕴花矢伤害。"""
    return DEFINITION.damage('clusterbloom_arrow', level, level_mode)


def c6_clusterbloom_arrow() -> Skill:
    """由硕实品论应果 · 额外藏蕴花矢（150% 攻击力）。"""
    return DEFINITION.damage('c6_clusterbloom_arrow', 10, 'final')


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """藏蕴破障 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """识果种雷 · 技能伤害。"""
    return DEFINITION.damage('skill', level, level_mode)


def tanglevine_shaft(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """造生缠藤箭 · 缠藤箭伤害。"""
    return DEFINITION.damage('tanglevine_shaft', level, level_mode)


def secondary_tanglevine_shaft(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """造生缠藤箭 · 次级缠藤箭伤害。"""
    return DEFINITION.damage('secondary_tanglevine_shaft', level, level_mode)


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = 'base',
                       travel: int | None = None) -> SkillAction:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Tighnari normal attack step must be 1..4, got {step!r}')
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
                        wreath: int | None = None) -> SkillAction:
    """重击瞄准射击：默认发射花筥箭（hold=2，附带 4 枚藏蕴花矢及六命额外 1 枚）。"""
    action = DEFINITION.action('charged_attack', level, level_mode)
    if hold is not None:
        action.params['hold'] = hold
    if travel is not None:
        action.params['travel'] = travel
    if wreath is not None:
        action.params['wreath'] = wreath
    return action


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base',
               travel: int | None = None) -> SkillAction:
    action = DEFINITION.action('skill', level, level_mode)
    if travel is not None:
        action.params['travel'] = travel
    return action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base',
               travel: int | None = None) -> SkillAction:
    action = DEFINITION.action('burst', level, level_mode)
    if travel is not None:
        action.params['travel'] = travel
    return action
