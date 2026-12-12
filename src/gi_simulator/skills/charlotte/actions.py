"""夏洛蒂：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 重击伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def spiritbreath_thorn(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """冷色摄影律 · 灵息之刺伤害"""
    return DEFINITION.damage('spiritbreath_thorn', level, level_mode)


def skill_press(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """取景·冰点构图法 · 点按拍照伤害"""
    return DEFINITION.damage('skill_press', level, level_mode)


def skill_hold(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """取景·冰点构图法 · 长按拍照伤害"""
    return DEFINITION.damage('skill_hold', level, level_mode)


def snappy_silhouette(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """取景·冰点构图法 · 「瞬时剪影」印记伤害"""
    return DEFINITION.damage('snappy_silhouette', level, level_mode)


def focused_impression(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """取景·冰点构图法 · 「聚焦印象」印记伤害"""
    return DEFINITION.damage('focused_impression', level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """定格·全方位确证 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def kamera_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """定格·全方位确证 · 相机伤害"""
    return DEFINITION.damage('kamera_damage', level, level_mode)


def c6_coordinated(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """六命「以有趣相关为要义」· 协同攻击"""
    return DEFINITION.damage('c6_coordinated', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: int = 0, targets: int = 1) -> SkillAction:
    params = {}
    if hold:
        params['hold'] = hold
    if targets != 1:
        params['targets'] = targets
    action = DEFINITION.action('skill', level, level_mode)
    return action.model_copy(update={'params': params}) if params else action


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base', hold: int = 1, targets: int = 1) -> SkillAction:
    params = {'hold': hold}
    if targets != 1:
        params['targets'] = targets
    return DEFINITION.action('skill_hold', level, level_mode).model_copy(update={'params': params})


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)
