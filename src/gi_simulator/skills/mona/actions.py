"""莫娜：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害，例如 ``damage('burst_explosion', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base', *, params=None) -> SkillAction:
    action = DEFINITION.action(key, level, level_mode)
    return action if not params else action.model_copy(update={'params': params})


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～4）。"""
    if n not in range(1, 5):
        raise ValueError('Mona normal attacks have four hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """重击；命中时消耗六命层数。"""
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_torrent(*, f: int = 0) -> SkillAction:
    """替代冲刺「虚实流动」：现身施加 1U 水附着（0 伤害）。"""
    return _action('torrent', 1, 'final', params={'f': f} if f else {})


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base', hold: int = 0) -> SkillAction:
    """水中幻愿：4 段持续伤害 + 1 段爆裂伤害；``hold=1`` 为长按。"""
    return _action('skill_hold' if hold else 'skill', level, level_mode)


def cast_skill_hold(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """水中幻愿·长按。"""
    return _action('skill_hold', level, level_mode)


def cast_a1_explosion(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """显式接口：突破一「老太婆来抓我啊！」自动虚影破裂（50% 水中幻愿爆裂伤害）。"""
    return _action('a1_explosion', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """星命定轨：施加泡影（0 伤害 1U 水）；非冻结受击或到期后破裂并开启星异。"""
    return _action('burst', level, level_mode)


def cast_burst_explosion(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """显式接口：泡影破裂伤害（2U 水元素爆发伤害）。"""
    return _action('burst_explosion', level, level_mode)
