"""琴：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('burst', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base', **params: int) -> SkillAction:
    action = DEFINITION.action(key, level, level_mode)
    return action.model_copy(update={'params': params}) if params else action


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）。"""
    if n not in range(1, 6):
        raise ValueError('Jean normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, hold: int = 0, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """风压剑：``hold`` 为长按帧数（0 为点按，至多 300）；一命在长按至少 60 帧时提高伤害。"""
    return _action('skill', level, level_mode, **({'hold': hold} if hold else {}))


def cast_burst(*, enter: int = 1, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """蒲公英之风：爆发伤害与 ``enter`` 次敌人进入领域的伤害；显式接口用 ``cast_field_tick`` 结算领域判定。"""
    return _action('burst', level, level_mode, **({'enter': enter} if enter != 1 else {}))


def cast_field_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """蒲公英领域的一次判定：第一次为全队治疗，之后为持续治疗，第 11 次同时结算离开领域的伤害。"""
    return _action('field_tick', level, level_mode)
