"""莱欧斯利：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast(key: str, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """完整动作：``normal_attack_N``（1～5）、``charged_attack``（惩戒·凌跃拳按施放时状态自动判定）、下落、``skill``、``burst``。"""
    return DEFINITION.action(key, level, level_mode)
