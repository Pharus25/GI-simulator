"""绮良良：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 三段伤害第一击。"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 三段伤害第二击。"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 四段伤害。"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 重击第一击。"""
    return DEFINITION.damage('charged_attack_1', level, level_mode)


def charged_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 重击第二击。"""
    return DEFINITION.damage('charged_attack_2', level, level_mode)


def charged_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 重击第三击。"""
    return DEFINITION.damage('charged_attack_3', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """箱纸切削术 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_kick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜喵町飞足 · 甩尾飞踢伤害。"""
    return DEFINITION.damage('skill_kick', level, level_mode)


def skill_parcel_hit(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜喵町飞足 · 猫箱急件冲撞伤害。"""
    return DEFINITION.damage('skill_parcel_hit', level, level_mode)


def skill_flipclaw(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """呜喵町飞足 · 翻正爪击伤害。"""
    return DEFINITION.damage('skill_flipclaw', level, level_mode)


def burst_hit(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秘法·惊喜特派 · 技能伤害。"""
    return DEFINITION.damage('burst_hit', level, level_mode)


def cardamom(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秘法·惊喜特派 · 猫草豆蔻爆炸伤害。"""
    return DEFINITION.damage('cardamom', level, level_mode)


def c4_cardamom() -> Skill:
    """四命 · 猫草小豆蔻协同攻击。"""
    return DEFINITION.damage('c4_cardamom', 1, 'final')


def cast_skill(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    hold: int = 0,
    short_hold: int = 0,
) -> SkillAction:
    params: dict[str, int] = {}
    if hold:
        params['hold'] = hold
    if short_hold:
        params['short_hold'] = short_hold
    return DEFINITION.action('skill', level, level_mode).model_copy(update={'params': params})


def cast_skill_hold(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    hold: int = 0,
    short_hold: int = 1,
) -> SkillAction:
    params: dict[str, int] = {}
    if hold:
        params['hold'] = hold
    elif short_hold:
        params['short_hold'] = short_hold
    return DEFINITION.action('skill_hold', level, level_mode).model_copy(update={'params': params})


def cast_burst(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    hits: int | None = None,
    mine_delay: int | None = None,
) -> SkillAction:
    params: dict[str, int] = {}
    if hits is not None:
        params['hits'] = hits
    if mine_delay is not None:
        params['mine_delay'] = mine_delay
    return DEFINITION.action('burst', level, level_mode).model_copy(update={'params': params})
