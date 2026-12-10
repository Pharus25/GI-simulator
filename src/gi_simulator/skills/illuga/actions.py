"""叶洛亚：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """普攻、战技与爆发各段的单段伤害（只含元素精通部分；防御力部分在命中前加入）。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key, level, level_mode):
    return DEFINITION.action(key, level, level_mode)


def cast_normal(index: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action(f'normal_attack_{index}', level, level_mode)


def cast_charged(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_skill(*, hold: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """衔莺破晓：点按或长按（``hold=True``），并给予队伍其他角色执灯之誓（突破一）。"""
    return _action('skill_hold' if hold else 'skill', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """鉴照无影：获得魇夜的莺歌与夜莺之歌。"""
    return _action('burst', level, level_mode)
