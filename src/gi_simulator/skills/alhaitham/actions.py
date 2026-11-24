"""艾尔海森：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION, MAX_MIRRORS


def damage(key: str, *, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害（元素精通附加伤害在命中阶段追加），例如 ``damage('projection_1')``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）；第三段包含两次伤害。持有琢光镜时转为草元素伤害。"""
    if n not in range(1, 6):
        raise ValueError('Alhaitham normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """重击（两剑）；不计算体力消耗。"""
    return _action('charged_attack', level, level_mode)


def cast_skill(*, hold: bool = False, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """共相·理式摹写：突进伤害并产生琢光镜。"""
    return _action('skill_hold' if hold else 'skill', level, level_mode)


def cast_projection(mirrors: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """琢光镜的光幕攻击；``mirrors`` 为触发时持有的琢光镜数量（1～3）。"""
    if mirrors not in range(1, MAX_MIRRORS + 1):
        raise ValueError('Projection Attacks need 1 to 3 Chisel-Light Mirrors')
    return _action(f'projection_{mirrors}', level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """殊境·显象缚结：消耗全部琢光镜，造成 4 + 2 × 消耗数次伤害。"""
    return _action('burst', level, level_mode)


def cast_burst_mirrors(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """爆发施放 2 秒后产生琢光镜（艾尔海森仍在场时由调用方执行）。"""
    return _action('burst_mirrors', level, level_mode)
