"""达达利亚：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    return DEFINITION.damage(key, level, level_mode)


def cast(key: str, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """完整动作：远程 ``normal_attack_N`` / ``aimed_shot`` / ``charged_attack``（满蓄力）/ 下落，``skill`` 进入近战状态，
    近战 ``melee_normal_attack_N`` / ``melee_charged_attack``，``skill_exit`` 回到远程状态，``burst``（魔弹一闪）/
    ``burst_melee``（尽灭水光），四命 ``c4_flash`` / ``c4_slash``。"""
    return DEFINITION.action(key, level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return cast('skill', level=level, level_mode=level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return cast('burst', level=level, level_mode=level_mode)
