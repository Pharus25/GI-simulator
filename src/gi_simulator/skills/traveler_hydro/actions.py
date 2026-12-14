"""旅行者（水）：单段伤害与完整施放的动作入口。"""
from gi_simulator.catalog.travelers import AETHER, LUMINE
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 重击伤害 [第一击]"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base',
                         variant: str = LUMINE) -> Skill:
    """异邦激流 · 重击伤害 [第二击]"""
    key = 'charged_attack_hit_2_aether' if variant == AETHER else 'charged_attack_hit_2'
    return DEFINITION.damage(key, level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦激流 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_dewdrop(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """水纹剑 · 露滴伤害"""
    return DEFINITION.damage('skill_dewdrop', level, level_mode)


def skill_torrent(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """水纹剑 · 喷发激流伤害"""
    return DEFINITION.damage('skill_torrent', level, level_mode)


def spiritbreath_thorn(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """水纹剑 · 灵息之刺伤害"""
    return DEFINITION.damage('spiritbreath_thorn', level, level_mode)


def burst_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """扬水制流 · 技能伤害"""
    return DEFINITION.damage('burst_tick', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base',
               hold_ticks: int | None = None, travel: int | None = None) -> SkillAction:
    action = DEFINITION.action('skill', level, level_mode)
    params = {}
    if hold_ticks is not None:
        params['hold_ticks'] = hold_ticks
    if travel is not None:
        params['travel'] = travel
    return action.model_copy(update={'params': params}) if params else action


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base',
                    hold_ticks: int = 22, travel: int = 6) -> SkillAction:
    action = DEFINITION.action('skill_hold', level, level_mode)
    return action.model_copy(update={'params': {'hold_ticks': hold_ticks, 'travel': travel}})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
