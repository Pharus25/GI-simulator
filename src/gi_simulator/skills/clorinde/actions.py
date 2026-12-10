"""克洛琳德：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast(key: str, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """完整动作：``normal_attack_N`` / ``charged_attack`` / 下落（夜巡外），``skill`` 进入夜巡，夜巡中 ``vigil_normal_attack_1``～``3``（驰猎）
    与 ``impale``（贯夜，形态按生命之契自动判定），``burst``。"""
    return DEFINITION.action(key, level, level_mode)
