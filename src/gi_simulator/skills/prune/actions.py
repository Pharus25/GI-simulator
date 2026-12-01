"""布伦妮：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """单段伤害：普攻各段 / charged_attack / 下落攻击 / skill_press / skill_recast_<元素> / burst / bell（诱巫饵铃）/
    hammer_<元素>（突破一）/ ricochet_skill_<元素>、ricochet_burst_<元素>（四命）。"""
    return DEFINITION.damage(key, level, level_mode)


def skill_press(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """叮铃铃·猎魔之音伤害"""
    return DEFINITION.damage('skill_press', level, level_mode)


def skill_recast(element: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """咚锵锵·裁魔之惩伤害（被扩散的元素：pyro / hydro / electro / cryo）"""
    return DEFINITION.damage(f'skill_recast_{element}', level, level_mode)


def burst_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """铃鸣·狩魔之刻 · 技能伤害"""
    return DEFINITION.damage('burst', level, level_mode)


def bell_damage(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """铃鸣·狩魔之刻 · 诱巫饵铃伤害"""
    return DEFINITION.damage('bell', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放叮铃铃·猎魔之音；被扩散的元素由 PruneInputs.element 声明，声明时开启重新施放窗口。"""
    return DEFINITION.action('skill', level, level_mode)


def cast_skill_recast(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放咚锵锵·裁魔之惩（需要 PruneState.recast）。"""
    return DEFINITION.action('skill_recast', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """施放铃鸣·狩魔之刻并进入寻猎模式（之后的 bell / hammer 由调用方或按帧适配器安排）。"""
    return DEFINITION.action('burst', level, level_mode)


def cast_bell(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('bell', level, level_mode)


def cast_hammer() -> SkillAction:
    """突破一的狩灾誓锤（元素由 PruneInputs.element 声明）。"""
    return DEFINITION.action('hammer')


def cast_ricochet(kind: str) -> SkillAction:
    """四命弹跳：kind 为 skill（来自咚锵锵·裁魔之惩）或 burst（来自突破一的誓锤）。"""
    if kind not in ('skill', 'burst'):
        raise ValueError("Prune's ricochet kind must be 'skill' or 'burst'")
    return DEFINITION.action(f'ricochet_{kind}')


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    if n not in (1, 2, 3):
        raise ValueError('Prune has three normal attack hits')
    return DEFINITION.action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action('charged_attack', level, level_mode)
