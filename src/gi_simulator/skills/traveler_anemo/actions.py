"""旅行者·风：单段伤害与完整施放的动作入口。"""
from enka.enums.gi import Element
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

ELEMENT_MAP = {
    'cryo': Element.CRYO,
    'pyro': Element.PYRO,
    'hydro': Element.HYDRO,
    'electro': Element.ELECTRO,
}


def _absorbed_skill(component: str, element: str, level: int | None, level_mode: LevelMode) -> Skill:
    if element not in ELEMENT_MAP:
        raise ValueError(f'Unsupported absorbed element for traveleranemo: {element!r}')
    skill = DEFINITION.damage(component, level, level_mode)
    return skill.model_copy(update={'element': ELEMENT_MAP[element]})


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 五段伤害"""
    return DEFINITION.damage('normal_attack_5', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 重击伤害 [第一击]"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 重击伤害 [第二击 · 荧]"""
    return DEFINITION.damage('charged_attack_hit_2', level, level_mode)


def charged_attack_hit_2_aether(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 重击伤害 [第二击 · 空]"""
    return DEFINITION.damage('charged_attack_hit_2_aether', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """异邦铁风 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def a1_wind_blade(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """裂空之风 · 风刃伤害"""
    return DEFINITION.damage('a1_wind_blade', level, level_mode)


def skill_initial_cutting(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """风涡剑 · 初始切割伤害"""
    return DEFINITION.damage('skill_initial_cutting', level, level_mode)


def skill_initial_cutting_absorb(
    *, element: str = 'cryo', level: int | None = None, level_mode: LevelMode = 'base'
) -> Skill:
    """风涡剑 · 初始切割附加元素伤害"""
    return _absorbed_skill('skill_initial_cutting_absorb', element, level, level_mode)


def skill_max_cutting(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """风涡剑 · 最大切割伤害"""
    return DEFINITION.damage('skill_max_cutting', level, level_mode)


def skill_max_cutting_absorb(
    *, element: str = 'cryo', level: int | None = None, level_mode: LevelMode = 'base'
) -> Skill:
    """风涡剑 · 最大切割附加元素伤害"""
    return _absorbed_skill('skill_max_cutting_absorb', element, level, level_mode)


def skill_initial_storm(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """风涡剑 · 初始爆风伤害"""
    return DEFINITION.damage('skill_initial_storm', level, level_mode)


def skill_initial_storm_absorb(
    *, element: str = 'cryo', level: int | None = None, level_mode: LevelMode = 'base'
) -> Skill:
    """风涡剑 · 初始爆风附加元素伤害"""
    return _absorbed_skill('skill_initial_storm_absorb', element, level, level_mode)


def skill_max_storm(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """风涡剑 · 最大爆风伤害"""
    return DEFINITION.damage('skill_max_storm', level, level_mode)


def skill_max_storm_absorb(
    *, element: str = 'cryo', level: int | None = None, level_mode: LevelMode = 'base'
) -> Skill:
    """风涡剑 · 最大爆风附加元素伤害"""
    return _absorbed_skill('skill_max_storm_absorb', element, level, level_mode)


def burst_dot(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """风息激荡 · 龙卷风伤害"""
    return DEFINITION.damage('burst_dot', level, level_mode)


def burst_absorb(
    *, element: str = 'cryo', level: int | None = None, level_mode: LevelMode = 'base'
) -> Skill:
    """风息激荡 · 附加元素伤害"""
    return _absorbed_skill('burst_absorb', element, level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放点按风涡剑"""
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(
    *, level: int = 10, level_mode: LevelMode = 'base', hold_ticks: int | None = None
) -> SkillAction:
    """施放长按风涡剑"""
    action = DEFINITION.action('skill_hold', level, level_mode)
    if hold_ticks is not None:
        return action.model_copy(update={'params': {'hold_ticks': hold_ticks}})
    return action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放风息激荡"""
    return DEFINITION.action('burst', level, level_mode)
