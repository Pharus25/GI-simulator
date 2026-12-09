"""瑶瑶：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 三段第一击。"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 三段第二击。"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 四段伤害。"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 重击伤害。"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """颠扑连环枪 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_radish(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """云台团团降芦菔 · 白玉萝卜伤害。"""
    return DEFINITION.damage('skill_radish', level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玉颗珊珊月中落 · 技能伤害。"""
    return DEFINITION.damage('burst_initial', level, level_mode)


def burst_radish(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """玉颗珊珊月中落 · 桂子仙机白玉萝卜伤害。"""
    return DEFINITION.damage('burst_radish', level, level_mode)


def c6_mega_radish(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """六命 · 超厉害·大萝卜伤害。"""
    return DEFINITION.damage('c6_mega_radish', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放元素战技：云台团团降芦菔。"""
    return DEFINITION.action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放元素爆发：玉颗珊珊月中落。"""
    return DEFINITION.action('burst', level, level_mode)


def cast_skill_radish(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """月桂·抛掷型投掷白玉萝卜。"""
    return DEFINITION.action('skill_radish', level, level_mode)


def cast_adeptal_radish(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """桂子仙机 · 白玉萝卜（动作键不以 burst 开头）。"""
    return DEFINITION.action('adeptal_radish', level, level_mode)


def cast_mega_radish(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """六命 · 超厉害·大萝卜。"""
    return DEFINITION.action('mega_radish', level, level_mode)
