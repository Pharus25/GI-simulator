"""夜兰：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('exquisite_throw', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～4）；第四段为两支箭。"""
    if n not in range(1, 5):
        raise ValueError('Yelan normal attacks have four hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_mastermind_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """六命运筹帷幄期间的第 n 段普通攻击：发射破局矢（第四段两支）。"""
    if n not in range(1, 5):
        raise ValueError('Yelan normal attacks have four hits')
    return _action(f'mastermind_normal_attack_{n}', level, level_mode)


def cast_aimed_shot(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """未蓄力的瞄准射击（物理）。"""
    return _action('aimed_shot', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """满蓄力瞄准射击；拥有破局时应改用 ``cast_breakthrough_barb``。"""
    return _action('charged_attack', level, level_mode)


def cast_breakthrough_barb(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """破局矢：消耗破局状态。"""
    return _action('charged_breakthrough_barb', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: int = 0) -> SkillAction:
    """萦络纵命索：标记并引爆络命丝；四命提高全队生命值上限。``hold`` 为长按帧数（按帧战斗中推迟引爆，伤害不变）。"""
    action = _action('skill', level, level_mode)
    return action.model_copy(update={'params': {'hold': hold}}) if hold else action


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """渊图玲珑骰：初始伤害并凝聚玄掷玲珑；六命进入运筹帷幄。"""
    return _action('burst', level, level_mode)


def cast_exquisite_throw() -> SkillAction:
    """玄掷玲珑的一次协同攻击（三支水箭，二命就绪时追加一支）；调用方确认触发与限频。"""
    return _action('exquisite_throw', 10)
