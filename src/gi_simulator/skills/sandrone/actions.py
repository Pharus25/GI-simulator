"""桑多涅：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害（星烁版本不含反应标记），例如 ``damage('beam', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～3）。"""
    if n not in (1, 2, 3):
        raise ValueError('Sandrone normal attacks have three hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, frames: int | None = None, beams: int | None = None, level: int = 10,
                        level_mode: LevelMode = 'base') -> SkillAction:
    """一次完整的解算（或功率过载射击），结算后计入功率提升。

    默认射线次数按当前解算功率决定；``beams`` 指定射线次数，``frames`` 指定首跳后的持续帧数（gcsim
    ``charge[beams=N]`` / ``charge[frames=N]``，二者不可同时使用）。
    """
    params = {k: v for k, v in (('frames', frames), ('beams', beams)) if v is not None}
    return _action('charged_attack', level, level_mode).model_copy(update={'params': params})


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """事象数式·游衍解析：两枚棱晶弹（第二枚辉映时为星烁伤害），降低解算功率。"""
    return _action('skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """事象数式·万理证毕：三次轰炸与负温聚能光束（辉映时为星烁伤害）。"""
    return _action('burst', level, level_mode)
