"""琳妮特：单段伤害与完整施放的动作入口。"""
from enka.enums.gi import Element
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

ELEMENT_MAP = {
    'cryo': Element.CRYO,
    'pyro': Element.PYRO,
    'hydro': Element.HYDRO,
    'electro': Element.ELECTRO,
}


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 三段伤害 [第一击]"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 三段伤害 [第二击]"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 重击伤害 [第一击]"""
    return DEFINITION.damage('charged_attack_hit_1', level, level_mode)


def charged_attack_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 重击伤害 [第二击]"""
    return DEFINITION.damage('charged_attack_hit_2', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """迅捷礼刺剑 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_thrust(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """谜影障身法 · 谜影突刺伤害"""
    return DEFINITION.damage('skill_thrust', level, level_mode)


def skill_blade(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """谜影障身法 · 流涌之刃伤害"""
    return DEFINITION.damage('skill_blade', level, level_mode)


def burst_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """魔术·运变惊奇 · 技能伤害"""
    return DEFINITION.damage('burst_initial', level, level_mode)


def bogglecat_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """魔术·运变惊奇 · 惊奇猫猫盒伤害"""
    return DEFINITION.damage('bogglecat_tick', level, level_mode)


def vivid_shot(*, element: str = 'cryo', level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """魔术·运变惊奇 · 彩练术弹伤害"""
    if element not in ELEMENT_MAP:
        raise ValueError(f'Unsupported vivid_shot element: {element!r}')
    skill = DEFINITION.damage('vivid_shot', level, level_mode)
    return skill.model_copy(update={'element': ELEMENT_MAP[element]})


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: int | None = None) -> SkillAction:
    action = DEFINITION.action('skill', level, level_mode)
    if hold is not None:
        return action.model_copy(update={'params': {'hold': hold}})
    return action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
