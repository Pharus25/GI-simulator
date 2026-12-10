"""荒泷一斗：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

NORMAL_KEYS = {
    1: ('normal_attack_1',),
    2: ('normal_attack_2',),
    3: ('normal_attack_3',),
    4: ('normal_attack_4',),
}


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 三段伤害。"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 四段伤害。"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def saichimonji_slash(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 左一文字斩伤害。"""
    return DEFINITION.damage('saichimonji_slash', level, level_mode)


def kesagiri_combo_slash(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 荒泷逆袈裟连斩伤害。"""
    return DEFINITION.damage('kesagiri_combo_slash', level, level_mode)


def kesagiri_final_slash(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 荒泷逆袈裟终结伤害。"""
    return DEFINITION.damage('kesagiri_final_slash', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """喧哗屋传说 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """魔杀绝技·赤牛发破！ · 技能伤害。"""
    return DEFINITION.damage('skill', level, level_mode)


def cast_normal_attack(step: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if step not in NORMAL_KEYS:
        raise ValueError(f'Invalid normal attack step for Arataki Itto: {step}')
    return DEFINITION.action(f'normal_attack_{step}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    params = {'collision': collision} if collision else {}
    return DEFINITION.action('low_plunge', level, level_mode).model_copy(update={'params': params})


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    params = {'collision': collision} if collision else {}
    return DEFINITION.action('high_plunge', level, level_mode).model_copy(update={'params': params})


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base',
               travel: int | None = None, ushihit: int | None = None) -> SkillAction:
    params = {}
    if travel is not None:
        params['travel'] = travel
    if ushihit is not None:
        params['ushihit'] = ushihit
    return DEFINITION.action('skill', level, level_mode).model_copy(update={'params': params})


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base',
                    travel: int | None = None, ushihit: int | None = None) -> SkillAction:
    params = {}
    if travel is not None:
        params['travel'] = travel
    if ushihit is not None:
        params['ushihit'] = ushihit
    return DEFINITION.action('skill_hold', level, level_mode).model_copy(update={'params': params})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base', prestack: int = 0) -> SkillAction:
    params = {'prestack': prestack} if prestack else {}
    return DEFINITION.action('burst', level, level_mode).model_copy(update={'params': params})
