"""可莉：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import (DEFINITION, NORMAL_TRAVEL_DEFAULT, SKILL_DEFAULT_BOUNCE, SKILL_DEFAULT_MINE,
                         SKILL_DEFAULT_MINE_DELAY)


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('skill_bounce', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base', *, params=None) -> SkillAction:
    action = DEFINITION.action(key, level, level_mode)
    return action if not params else action.model_copy(update={'params': params})


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base',
                       travel: int = NORMAL_TRAVEL_DEFAULT) -> SkillAction:
    """普通攻击第 n 段（1～3）；``travel`` 为投射物飞行帧数（默认 10）。"""
    if n not in range(1, 4):
        raise ValueError('Klee normal attacks have three hits')
    params = {} if travel == NORMAL_TRAVEL_DEFAULT else {'travel': travel}
    return _action(f'normal_attack_{n}', level, level_mode, params=params)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base',
                        travel: int = NORMAL_TRAVEL_DEFAULT) -> SkillAction:
    """重击；消耗爆裂火花时伤害提升 50%，暴击触发突破四全队回能。"""
    params = {} if travel == NORMAL_TRAVEL_DEFAULT else {'travel': travel}
    return _action('charged_attack', level, level_mode, params=params)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    return _action('low_plunge', level, level_mode, params={'collision': collision} if collision else {})


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base', collision: int = 0) -> SkillAction:
    return _action('high_plunge', level, level_mode, params={'collision': collision} if collision else {})


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', bounce: int = SKILL_DEFAULT_BOUNCE,
               mine: int = SKILL_DEFAULT_MINE, mine_delay: int = SKILL_DEFAULT_MINE_DELAY,
               release: int = 1) -> SkillAction:
    """蹦蹦炸弹：默认 1 次弹跳与 2 枚诡雷；``release=0`` 表示战技接爆发取消（仅触发施放事件）。"""
    params = {'bounce': bounce, 'mine': mine, 'mine_delay': mine_delay, 'release': release}
    return _action('skill', level, level_mode, params=params)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """轰轰火花：开启轰轰火花状态；六命同时提供全队 10% 火元素伤害加成。"""
    return _action('burst', level, level_mode)


def cast_burst_wave(*, level: int = 10, level_mode: LevelMode = 'base', hits: int = 3) -> SkillAction:
    """显式接口：结算一波轰轰火花（3～5 段）。"""
    return _action('burst_wave', level, level_mode, params={'hits': hits})


def cast_c1_spark(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """显式接口：结算一次一命「连环轰隆」火花攻击（需一命）。"""
    return _action('c1_spark', level, level_mode)


def cast_c4_explosion(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """显式接口：结算四命「一触即发」退场爆炸并结束轰轰火花（需四命）。"""
    return _action('c4_explosion', level, level_mode)
