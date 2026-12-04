"""千织：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, KINU_DMG_RATIO


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 一段伤害。"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 二段伤害。"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 三段伤害第一段。"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 三段伤害第二段。"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 四段伤害。"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 重击第一段伤害。"""
    return DEFINITION.damage('charged_attack_1', level, level_mode)


def charged_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 重击第二段伤害。"""
    return DEFINITION.damage('charged_attack_2', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 下坠期间伤害。"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 低空坠地冲击伤害。"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """心织刀流 · 高空坠地冲击伤害。"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill_upward_sweep(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """羽袖一触 · 上挑攻击伤害（攻击力部分，防御力部分由机制在命中前叠加）。"""
    return DEFINITION.damage('skill_upward_sweep', level, level_mode)


def tamoto(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """羽袖一触 · 袖伤害（攻击力部分）。"""
    return DEFINITION.damage('tamoto', level, level_mode)


def tamoto_construct(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """羽袖一触 · 额外袖伤害（攻击力部分）。"""
    return DEFINITION.damage('tamoto_construct', level, level_mode)


def a1_tapestry(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """量体裁衣 · 织锦协同攻击（100% 上挑攻击伤害）。"""
    return DEFINITION.damage('a1_tapestry', level, level_mode)


def kinu(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """落染五色 / 衣裁三礼 · 绢伤害（170% 袖伤害，倍率乘数在机制层应用）。"""
    return DEFINITION.damage('kinu', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """二刀之形·比翼 · 技能伤害（攻击力部分）。"""
    return DEFINITION.damage('burst', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: int = 0) -> SkillAction:
    if hold not in (0, 1):
        raise ValueError(f'chiori skill hold param must be 0 or 1, got {hold!r}')
    action = DEFINITION.action('skill_hold' if hold else 'skill', level, level_mode)
    return action.model_copy(update={'params': {'hold': hold}})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
