"""阿蕾奇诺：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害（红死之宴与六命的追加伤害在命中阶段加入）。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～6）；第四段包含两次伤害。"""
    if n not in range(1, 7):
        raise ValueError('Arlecchino normal attacks have six hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base', early_cancel: bool = False) -> SkillAction:
    """重击：先回收血偿勒令，再造成伤害；不计算体力消耗。``early_cancel=True`` 只回收勒令
    （gcsim ``charge[early_cancel=1]``）。"""
    action = _action('charged_attack', level, level_mode)
    return action.model_copy(update={'params': {'early_cancel': 1}}) if early_cancel else action


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """万相化灰：尖刺与切斩，切斩命中施加血偿勒令。"""
    return _action('skill', level, level_mode)


def cast_directive_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """血偿勒令的一次伤害（调用方确认勒令仍存在）。"""
    return _action('directive_tick', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """厄月将升：回收勒令、造成伤害并治疗自己。"""
    return _action('burst', level, level_mode)


def cast_c2_bloodfire() -> SkillAction:
    """二命：回收血偿勒令·结时的厄月血火。"""
    return _action('c2_bloodfire', 10, 'final')
