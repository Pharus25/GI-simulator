"""玛薇卡：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'normal_attack_{index}', level, level_mode)


def cast_bike(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(f'bike_attack_{index}', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill_hold', level, level_mode)


def cast_skill_recast() -> SkillAction:
    """再次施放：夜魂加持中、战技冷却时切换焚曜之环 / 驰轮车，不造成伤害。"""
    return DEFINITION.action('skill_recast', 10, 'base')


def cast_ring() -> SkillAction:
    return DEFINITION.action('ring', 10, 'final')


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('burst', level, level_mode)


def cast_bike_charged(*, hold: int | None = None, final: bool = False, level: int = 10,
                      level_mode: LevelMode = 'base') -> SkillAction:
    """驰轮车重击的一段：默认一次重击循环伤害，``final=True`` 为终结伤害。转圈命中次数与时机只在按帧战斗中排定
    （``charged_attack``、``charged_attack[hold=N]``、``charged_attack[final=1]``）。"""
    params = {k: v for k, v in (('hold', hold), ('final', 1 if final else None)) if v is not None}
    return DEFINITION.action('bike_charged', level, level_mode).model_copy(update={'params': params})


def cast_bike_dash(*, collision: bool = True, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """驰轮车冲刺：消耗 10 点夜魂值，``collision=False`` 时不造成伤害。按帧战斗中写作 ``dash``（``dash[travel=N]``、
    ``dash[collision=0]``、``dash[charge_cancel=1]``）。"""
    params = {} if collision else {'collision': 0}
    return DEFINITION.action('bike_dash', level, level_mode).model_copy(update={'params': params})
