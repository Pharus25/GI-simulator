"""八重神子：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast(key: str, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """完整动作：``normal_attack_N``（1～3）、``charged_attack``、下落、``skill``（创造杀生樱）、``sakura_tick``（一次落雷）、
    ``burst``（摧毁全部杀生樱并降下天狐霆雷）。"""
    return DEFINITION.action(key, level, level_mode)
