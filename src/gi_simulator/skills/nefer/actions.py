"""奈芙尔：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.enums import Reaction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, PHANTASM_DEW_COST


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 三段伤害（共两段）"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 重击（蛇行结束伤害）"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """游虵吐信 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """弈术·千夜一舞 · 技能伤害（攻击力部分；精通部分在命中阶段追加）"""
    return DEFINITION.damage('skill', level, level_mode)


def phantasm_self_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """幻戏自身一段伤害（攻击力部分；精通部分在命中阶段追加）"""
    return DEFINITION.damage('phantasm_self_1', level, level_mode)


def phantasm_self_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """幻戏自身二段伤害（攻击力部分；精通部分在命中阶段追加）"""
    return DEFINITION.damage('phantasm_self_2', level, level_mode)


def phantasm_shade_1(*, level: int | None = None, level_mode: LevelMode = 'base',
                     dew_cost: int = 0) -> Skill:
    """幻戏虚影一段伤害（视为月绽放伤害）"""
    return DEFINITION.damage('phantasm_shade_1', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.LUNAR_BLOOM, 'verdant_dew_cost': dew_cost}
    )


def phantasm_shade_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """幻戏虚影二段伤害（视为月绽放伤害）"""
    return DEFINITION.damage('phantasm_shade_2', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.LUNAR_BLOOM}
    )


def phantasm_shade_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """幻戏虚影三段伤害（视为月绽放伤害）"""
    return DEFINITION.damage('phantasm_shade_3', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.LUNAR_BLOOM}
    )


def c6_phantasm_self_2() -> Skill:
    """六命幻戏自身二段转化（85% 元素精通月绽放伤害）"""
    return DEFINITION.damage('c6_phantasm_self_2', None, 'final').model_copy(
        update={'reaction_damage': Reaction.LUNAR_BLOOM}
    )


def c6_phantasm_extra() -> Skill:
    """六命幻戏终结追加（120% 元素精通月绽放伤害）"""
    return DEFINITION.damage('c6_phantasm_extra', None, 'final').model_copy(
        update={'reaction_damage': Reaction.LUNAR_BLOOM}
    )


def burst_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣约·真眸幻戏 · 一段伤害（攻击力部分；精通部分在命中阶段追加）"""
    return DEFINITION.damage('burst_1', level, level_mode)


def burst_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣约·真眸幻戏 · 二段伤害（攻击力部分；精通部分在命中阶段追加）"""
    return DEFINITION.damage('burst_2', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_charged(*, level: int = 10, level_mode: LevelMode = 'base', frames: int | None = None) -> SkillAction:
    params = {} if frames is None else {'frames': frames}
    return DEFINITION.action('charged_attack', level, level_mode, params=params)


def cast_phantasm(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('phantasm', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def default_phantasm_dew_cost() -> int:
    return PHANTASM_DEW_COST
