"""伊涅芙：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.enums import Reaction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION

BASIC_KEYS = ('normal_attack_1', 'normal_attack_2', 'normal_attack_3_hit_1', 'normal_attack_3_hit_2',
              'normal_attack_4', 'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge')


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """普攻、战技、放电与爆发的单段伤害。"""
    return DEFINITION.damage(key, level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "涤净模式·稳态载频 · 技能伤害"
    return DEFINITION.damage('skill', level, level_mode)


def birgitta_discharge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "涤净模式·稳态载频 · 薇尔琪塔放电伤害"
    return DEFINITION.damage('birgitta_discharge', level, level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "至高律令·全域扫灭 · 技能伤害"
    return DEFINITION.damage('burst', level, level_mode)


def lunar_strike(key: str) -> Skill:
    """直接月感电伤害：a1_discharge（突破一）、c2_edict（二命）、c6_strike（六命）。"""
    if key not in ('a1_discharge', 'c2_edict', 'c6_strike'):
        raise ValueError(f'Unknown Ineffa Lunar-Charged strike: {key}')
    return DEFINITION.damage(key, level_mode='final').model_copy(update={'reaction_damage': Reaction.LUNAR_CHARGED})


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_birgitta_discharge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """薇尔琪塔的一次放电（后台周期动作）。"""
    return DEFINITION.action('birgitta_tick', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
