"""爱可菲：单段伤害与完整施放的动作入口。"""

from .definition import DEFINITION
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from gi_simulator.models.constellations import LevelMode


__all__ = [
    'normal_attack_1', 'normal_attack_2', 'normal_attack_3_hit_1', 'normal_attack_3_hit_2',
    'charged_attack', 'plunge_collision', 'low_plunge', 'high_plunge',
    'skill_initial', 'skill_tick', 'arkhe', 'burst',
    'cast_normal_attack_1', 'cast_normal_attack_2', 'cast_normal_attack_3',
    'cast_charged_attack', 'cast_plunge_collision', 'cast_low_plunge', 'cast_high_plunge',
    'cast_skill', 'cast_burst', 'cast_skill_tick', 'recovery_tick',
    'cast_c6_followup', 'c6_followup', 'cast_arkhe',
]


def _damage(name, *, level=None, level_mode='base'):
    return DEFINITION.damage(name, level, level_mode)


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 一段伤害'
    return _damage('normal_attack_1', level=level, level_mode=level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 二段伤害'
    return _damage('normal_attack_2', level=level, level_mode=level_mode)


def normal_attack_3_hit_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 三段伤害 [param3]'
    return _damage('normal_attack_3_hit_1', level=level, level_mode=level_mode)


def normal_attack_3_hit_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 三段伤害 [param4]'
    return _damage('normal_attack_3_hit_2', level=level, level_mode=level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 重击伤害'
    return _damage('charged_attack', level=level, level_mode=level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 下坠期间伤害'
    return _damage('plunge_collision', level=level, level_mode=level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 低空/高空坠地冲击伤害 [param8]'
    return _damage('low_plunge', level=level, level_mode=level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '后厨手艺 · 低空/高空坠地冲击伤害 [param9]'
    return _damage('high_plunge', level=level, level_mode=level_mode)


def skill_initial(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '低温烹饪 · 技能伤害'
    return _damage('skill_initial', level=level, level_mode=level_mode)


def skill_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '低温烹饪 · 冻霜芭菲伤害'
    return _damage('skill_tick', level=level, level_mode=level_mode)


def arkhe(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '低温烹饪 · 流涌之刃伤害'
    return _damage('arkhe', level=level, level_mode=level_mode)


def burst(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    '花刀技法 · 技能伤害'
    return _damage('burst', level=level, level_mode=level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack_1(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第一段。"""
    return _action('normal_attack_1', level, level_mode)


def cast_normal_attack_2(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第二段。"""
    return _action('normal_attack_2', level, level_mode)


def cast_normal_attack_3(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第三段，按顺序包含两次伤害。"""
    return _action('normal_attack_3', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """一次重击；不计算体力消耗。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """下坠期间的一次碰撞伤害，按实际命中情况单独调用。"""
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """低空下落攻击的落地伤害，不包含下坠期间的碰撞。"""
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """高空下落攻击的落地伤害，不包含下坠期间的碰撞。"""
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """点按低温烹饪：初始伤害、命中减抗、后续攻击说明。"""
    return _action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """花刀技法：伤害、全队治疗、命中减抗、持续治疗说明。"""
    return _action('burst', level, level_mode)


def cast_skill_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """冻霜芭菲：计算一次持续攻击，调用者确认该次攻击发生。"""
    return _action('skill_tick', level, level_mode)


def cast_arkhe(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """流涌之刃：调用者确认点按战技时冷却已就绪。"""
    return _action('arkhe', level, level_mode)


def recovery_tick() -> SkillAction:
    """康复食疗：计算一次当前场上角色治疗，调用者确认效果仍生效。"""
    return _action('recovery_tick', 10)


def c6_followup(*, level=None, level_mode='final'):
    return DEFINITION.damage('c6_followup', level, level_mode)


def cast_c6_followup() -> SkillAction:
    """Caller confirms active cold storage, a qualifying hit, and the 0.5s cooldown."""
    return _action('c6_followup', 10)
