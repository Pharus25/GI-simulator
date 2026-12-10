"""嘉明：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFAULT_MAN_CHAI_BURST_DELAY, DEFINITION


def parse_man_chai_delay(params: dict | None, *, default: int) -> int:
    """校验并返回猊兽·文仔返回延迟（帧）。0 或未填写时使用默认值。"""
    if not params or 'man_chai_delay' not in params:
        return default
    raw = params['man_chai_delay']
    if isinstance(raw, bool) or not isinstance(raw, int) or raw < 0:
        raise ValueError(f'gaming: man_chai_delay must be a non-negative integer, got {raw!r}')
    return default if raw == 0 else raw


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 一段伤害"""
    return DEFINITION.damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 二段伤害"""
    return DEFINITION.damage('normal_attack_2', level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 三段伤害"""
    return DEFINITION.damage('normal_attack_3', level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 四段伤害"""
    return DEFINITION.damage('normal_attack_4', level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 重击循环伤害"""
    return DEFINITION.damage('charged_attack', level, level_mode)


def charged_attack_finish(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 重击终结伤害"""
    return DEFINITION.damage('charged_attack_finish', level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 下坠期间伤害"""
    return DEFINITION.damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 低空坠地冲击伤害"""
    return DEFINITION.damage('low_plunge', level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """刃爪悬星 · 高空坠地冲击伤害"""
    return DEFINITION.damage('high_plunge', level, level_mode)


def charmed_cloudstrider(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """瑞兽登高楼 · 下落攻击·踏云献瑞伤害"""
    return DEFINITION.damage('charmed_cloudstrider', level, level_mode)


def suanni_smash(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """璨焰金猊舞 · 猊兽·文仔砸击伤害"""
    return DEFINITION.damage('suanni_smash', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('skill', level, level_mode)


def cast_charmed_cloudstrider(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    man_chai_delay: int | None = None,
) -> SkillAction:
    action = DEFINITION.action('charmed_cloudstrider', level, level_mode)
    if man_chai_delay is None:
        return action
    delay = parse_man_chai_delay({'man_chai_delay': man_chai_delay}, default=man_chai_delay)
    return action.model_copy(update={'params': {'man_chai_delay': delay}})


def cast_burst(
    *,
    level: int = 10,
    level_mode: LevelMode = 'base',
    man_chai_delay: int | None = None,
) -> SkillAction:
    action = DEFINITION.action('burst', level, level_mode)
    if man_chai_delay is None:
        return action
    delay = parse_man_chai_delay({'man_chai_delay': man_chai_delay}, default=DEFAULT_MAN_CHAI_BURST_DELAY)
    return action.model_copy(update={'params': {'man_chai_delay': delay}})
