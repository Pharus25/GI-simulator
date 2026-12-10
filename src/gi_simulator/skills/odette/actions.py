"""奥黛塔：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def damage(key: str, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    """按分量名构造单段伤害（不含星烁标记），例如 ``damage('plume', 10)``。"""
    return DEFINITION.damage(key, level, level_mode)


def _action(key: str, level: int, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action(key, level, level_mode)


def cast_normal_attack(n: int, *, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """普通攻击第 n 段（1～5）；第三段两次伤害。"""
    if n not in range(1, 6):
        raise ValueError('Odette normal attacks have five hits')
    return _action(f'normal_attack_{n}', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """柔板·幻灵夜舞：冰元素伤害并召唤独舞倒影，开启六秒破晓终奏窗口。"""
    return _action('skill', level, level_mode)


def cast_skill_recast(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """柔板·破晓终奏：三次冰元素伤害与一次星烁伤害；按 OdetteState.radiance 选择星超导或星扩散。"""
    return _action('skill_recast', level, level_mode)


def cast_double_tick() -> SkillAction:
    """独舞倒影的一次舞步（拂羽/旋翼交替）；调用方确认间隔。"""
    return _action('double_tick', 10)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    """疾板·苍羽一梦：四段冰元素伤害，召唤或刷新倒影，最终段命中后获得雪鹄之梦。"""
    return _action('burst', level, level_mode)
