"""薇斯纳：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害（星扩散版本不含反应标记），例如 ``damage('blade_3', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～6）；巡风列装中转为风元素并唤出风翎。"""
    if n not in range(1, 7):
        raise ValueError('Vesna normal attacks have six hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """操典·制胜有道：不处于巡风列装时进入该模式；模式中等同于 ``cast_windborne``。"""
    return _action('skill', level, level_mode)


def cast_windborne(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """翔风剑：消耗一层剑气，按当前境界（一至三阶）造成伤害并唤出灵剑。"""
    return _action('windborne', level, level_mode)


def cast_transpose(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """六命翔风剑·变移：施放最高境界翔风剑后五秒内。"""
    return _action('transpose', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """致礼·献予女皇陛下：灵剑（辉映·星扩散时为星扩散伤害），获得一层剑气。"""
    return _action('burst', level, level_mode)
