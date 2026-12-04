"""芭芭拉：单段伤害与完整施放的动作入口。"""
from gi_simulator.models.constellations import LevelMode
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill
from .definition import DEFINITION


def normal_attack_1(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 一段伤害"
    return DEFINITION.damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 二段伤害"
    return DEFINITION.damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 三段伤害"
    return DEFINITION.damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 四段伤害"
    return DEFINITION.damage("normal_attack_4", level, level_mode)


def charged_attack(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 重击伤害"
    return DEFINITION.damage("charged_attack", level, level_mode)


def plunge_collision(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 下坠期间伤害"
    return DEFINITION.damage("plunge_collision", level, level_mode)


def low_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 低空坠地冲击伤害"
    return DEFINITION.damage("low_plunge", level, level_mode)


def high_plunge(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "水之浅唱 · 高空坠地冲击伤害"
    return DEFINITION.damage("high_plunge", level, level_mode)


def skill_droplet(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "演唱，开始♪ · 水珠伤害"
    return DEFINITION.damage("skill_droplet", level, level_mode)


def melody_tick(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:
    "演唱，开始♪ · 歌声之环旋律水元素命中"
    return DEFINITION.damage("melody_tick", level, level_mode)


def cast_skill(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("skill", level, level_mode)


def cast_burst(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("burst", level, level_mode)


def cast_melody_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("melody_tick", level, level_mode)


def cast_self_tick(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:
    return DEFINITION.action("self_tick", level, level_mode)
