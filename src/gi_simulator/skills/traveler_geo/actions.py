"""旅行者（岩）：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import BURST_DEFAULT_HITS, BURST_MAX_WALLS, DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 重击伤害 [第一击]"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 重击伤害 [第二击 · 荧]"""
    return DEFINITION.damage('charged_attack_hit_2', level, level_mode)


def charged_attack_hit_2_aether(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 重击伤害 [第二击 · 空]"""
    return DEFINITION.damage('charged_attack_hit_2_aether', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦岩锋 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def a4_collapse(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """狂乱的崩岩 · 崩毁伤害"""
    return DEFINITION.damage('a4_collapse', level, level_mode)


def skill_meteorite(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """星陨剑 · 技能伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def c2_explosion(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """不稳的熔岩 · 荒星碎裂爆炸伤害"""
    return DEFINITION.damage('c2_explosion', level, level_mode)


def burst_wave(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """岩潮叠嶂 · 地震波单次伤害"""
    return DEFINITION.damage('burst_wave', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base',
               hold: bool = False, no_meteorite: bool = False) -> SkillAction:
    key = 'skill_hold' if hold else 'skill'
    action = DEFINITION.action(key, level, level_mode)
    if no_meteorite:
        return action.model_copy(update={'params': {'no_meteorite': 1}})
    return action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base',
               hits: int = BURST_DEFAULT_HITS, construct_limit: int = BURST_MAX_WALLS) -> SkillAction:
    action = DEFINITION.action('burst', level, level_mode)
    params = {}
    if hits != BURST_DEFAULT_HITS:
        params['hits'] = hits
    if construct_limit != BURST_MAX_WALLS:
        params['construct_limit'] = construct_limit
    if params:
        return action.model_copy(update={'params': params})
    return action
