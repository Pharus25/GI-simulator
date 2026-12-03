"""赛诺：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.enums import Reaction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 三段伤害（第一击）"""
    return DEFINITION.damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 三段伤害（第二击）"""
    return DEFINITION.damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """七圣枪术 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def skill(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秘仪·律渊渡魂 · 技能伤害"""
    return DEFINITION.damage('skill', level, level_mode)


def mortuary_rite(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """秘仪·律渊渡魂 · 冥祭伤害"""
    return DEFINITION.damage('mortuary_rite', level, level_mode)


def pactsworn_normal_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 一段伤害"""
    return DEFINITION.damage('pactsworn_normal_1', level, level_mode)


def pactsworn_normal_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 二段伤害"""
    return DEFINITION.damage('pactsworn_normal_2', level, level_mode)


def pactsworn_normal_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 三段伤害"""
    return DEFINITION.damage('pactsworn_normal_3', level, level_mode)


def pactsworn_normal_4_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 四段伤害（第一击）"""
    return DEFINITION.damage('pactsworn_normal_4_hit_1', level, level_mode)


def pactsworn_normal_4_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 四段伤害（第二击）"""
    return DEFINITION.damage('pactsworn_normal_4_hit_2', level, level_mode)


def pactsworn_normal_5(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 五段伤害"""
    return DEFINITION.damage('pactsworn_normal_5', level, level_mode)


def pactsworn_charged(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 重击伤害"""
    return DEFINITION.damage('pactsworn_charged', level, level_mode)


def pactsworn_plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 下坠期间伤害"""
    return DEFINITION.damage('pactsworn_plunge_collision', level, level_mode)


def pactsworn_low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 低空坠地冲击伤害"""
    return DEFINITION.damage('pactsworn_low_plunge', level, level_mode)


def pactsworn_high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """圣仪·煟煌随狼行 · 高空坠地冲击伤害"""
    return DEFINITION.damage('pactsworn_high_plunge', level, level_mode)


def duststalker_bolt(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """落羽的裁择 · 渡荒之雷"""
    return DEFINITION.damage('duststalker_bolt', level, level_mode)


def c6_duststalker_bolt(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """羽仪·裁落钧衡 · 渡荒之雷（六命）"""
    return DEFINITION.damage('c6_duststalker_bolt', level, level_mode)


def duststalker_bolt_stellar(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """启示 · 渡荒之雷（直接星超导伤害）"""
    return DEFINITION.damage('duststalker_bolt_stellar', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.STELLAR_CONDUCT},
    )


def c6_duststalker_bolt_stellar(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """启示 · 渡荒之雷（六命直接星超导伤害）"""
    return DEFINITION.damage('c6_duststalker_bolt_stellar', level, level_mode).model_copy(
        update={'reaction_damage': Reaction.STELLAR_CONDUCT},
    )


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_mortuary_rite(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('mortuary_rite', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
