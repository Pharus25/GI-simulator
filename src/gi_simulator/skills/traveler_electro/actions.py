"""旅行者（雷）：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, SKILL_DEFAULT_HITS


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 重击伤害 [第一击]"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 重击伤害 [第二击]"""
    return DEFINITION.damage('charged_attack_hit_2', level, level_mode)


def charged_attack_hit_2_aether(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 重击伤害 [第二击 · 空]"""
    return DEFINITION.damage('charged_attack_hit_2_aether', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦惊雷 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_blade(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """雷影剑 · 技能伤害"""
    return DEFINITION.damage('skill_blade', level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """雷轰电转 · 技能伤害"""
    return DEFINITION.damage('burst_initial', level, level_mode)


def falling_thunder(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """雷轰电转 · 威光落雷伤害"""
    return DEFINITION.damage('falling_thunder', level, level_mode)


def cast_skill(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    hits: int = SKILL_DEFAULT_HITS,
    max_amulets: int | None = None,
    amulet_delay: int | None = None,
) -> SkillAction:
    params: dict[str, int] = {'hits': hits} if hits != SKILL_DEFAULT_HITS else {}
    if max_amulets is not None:
        params['max_amulets'] = max_amulets
    if amulet_delay is not None:
        params['amulet_delay'] = amulet_delay
    action = DEFINITION.action('skill', level, level_mode)
    return action.model_copy(update={'params': params}) if params else action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
