"""丝柯克的单段技能与动作。数值来自固定版本 genshin-db；不内置时钟。"""

from .definition import DEFINITION
from gi_simulator.models.actions import SkillAction
from gi_simulator.models.skill import Skill


def _damage(key, level=10, level_mode='base'):
    return DEFINITION.damage(key, level, level_mode)


def _action(key, level=10, level_mode='base'):
    return DEFINITION.action(key, level, level_mode)

def normal_attack_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_1', level, level_mode)


def normal_attack_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_2', level, level_mode)


def normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_3_hit_1', level, level_mode)


def normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_3_hit_2', level, level_mode)


def normal_attack_4(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_4', level, level_mode)


def normal_attack_5(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('normal_attack_5', level, level_mode)


def charged_attack_hit(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('charged_attack_hit', level, level_mode)


def plunge_collision(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('plunge_collision', level, level_mode)


def low_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('low_plunge', level, level_mode)


def high_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('high_plunge', level, level_mode)


def flash_normal_attack_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_1', level, level_mode)


def flash_normal_attack_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_2', level, level_mode)


def flash_normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_3_hit_1', level, level_mode)


def flash_normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_3_hit_2', level, level_mode)


def flash_normal_attack_4_hit_1(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_4_hit_1', level, level_mode)


def flash_normal_attack_4_hit_2(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_4_hit_2', level, level_mode)


def flash_normal_attack_5(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_normal_attack_5', level, level_mode)


def flash_charged_attack_hit(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_charged_attack_hit', level, level_mode)


def flash_plunge_collision(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_plunge_collision', level, level_mode)


def flash_low_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_low_plunge', level, level_mode)


def flash_high_plunge(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('flash_high_plunge', level, level_mode)


def burst_slash(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('burst_slash', level, level_mode)


def burst_final(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('burst_final', level, level_mode)


def c1_blade(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c1_blade', level, level_mode)


def c6_normal(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c6_normal', level, level_mode)


def c6_burst(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c6_burst', level, level_mode)


def c6_counter(*, level: int = 10, level_mode='base') -> Skill:
    return _damage('c6_counter', level, level_mode)


def cast_normal_attack_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_1', level, level_mode)


def cast_normal_attack_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_2', level, level_mode)


def cast_normal_attack_3(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_3', level, level_mode)


def cast_normal_attack_4(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_4', level, level_mode)


def cast_normal_attack_5(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_5', level, level_mode)


def cast_flash_normal_attack_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_1', level, level_mode)


def cast_flash_normal_attack_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_2', level, level_mode)


def cast_flash_normal_attack_3(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_3', level, level_mode)


def cast_flash_normal_attack_4(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_4', level, level_mode)


def cast_flash_normal_attack_5(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_5', level, level_mode)


def cast_charged_attack(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('charged_attack', level, level_mode)


def cast_flash_charged_attack(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_charged_attack', level, level_mode)


def cast_plunge_collision(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('plunge_collision', level, level_mode)


def cast_low_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('low_plunge', level, level_mode)


def cast_high_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('high_plunge', level, level_mode)


def cast_flash_plunge_collision(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_plunge_collision', level, level_mode)


def cast_flash_low_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_low_plunge', level, level_mode)


def cast_flash_high_plunge(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_high_plunge', level, level_mode)


def cast_skill(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('skill', level, level_mode)


def cast_hold_skill(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('skill_hold', level, level_mode)


def end_stance(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('end_stance', level, level_mode)


def cast_burst(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('burst', level, level_mode)


def cast_burst_ruin(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('burst_ruin', level, level_mode)


def cast_burst_extinction(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('burst_extinction', level, level_mode)


def absorb_rifts(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('absorb_rifts', level, level_mode)


def receive_hit(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('receive_hit', level, level_mode)


def record_rift(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('record_rift', level, level_mode)


__all__ = ['normal_attack_1',
 'normal_attack_2',
 'normal_attack_3_hit_1',
 'normal_attack_3_hit_2',
 'normal_attack_4',
 'normal_attack_5',
 'charged_attack_hit',
 'plunge_collision',
 'low_plunge',
 'high_plunge',
 'flash_normal_attack_1',
 'flash_normal_attack_2',
 'flash_normal_attack_3_hit_1',
 'flash_normal_attack_3_hit_2',
 'flash_normal_attack_4_hit_1',
 'flash_normal_attack_4_hit_2',
 'flash_normal_attack_5',
 'flash_charged_attack_hit',
 'flash_plunge_collision',
 'flash_low_plunge',
 'flash_high_plunge',
 'burst_slash',
 'burst_final',
 'c1_blade',
 'c6_normal',
 'c6_burst',
 'c6_counter',
 'cast_normal_attack_1',
 'cast_normal_attack_2',
 'cast_normal_attack_3',
 'cast_normal_attack_4',
 'cast_normal_attack_5',
 'cast_flash_normal_attack_1',
 'cast_flash_normal_attack_2',
 'cast_flash_normal_attack_3',
 'cast_flash_normal_attack_4',
 'cast_flash_normal_attack_5',
 'cast_charged_attack',
 'cast_flash_charged_attack',
 'cast_plunge_collision',
 'cast_low_plunge',
 'cast_high_plunge',
 'cast_flash_plunge_collision',
 'cast_flash_low_plunge',
 'cast_flash_high_plunge',
 'cast_skill',
 'cast_hold_skill',
 'end_stance',
 'cast_burst',
 'cast_burst_ruin',
 'cast_burst_extinction',
 'absorb_rifts',
 'receive_hit',
 'record_rift']


def cast_normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_3_hit_1', level, level_mode)


def cast_normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('normal_attack_3_hit_2', level, level_mode)


def cast_charged_attack_hit(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('charged_attack_hit', level, level_mode)


def cast_flash_normal_attack_3_hit_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_3_hit_1', level, level_mode)


def cast_flash_normal_attack_3_hit_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_3_hit_2', level, level_mode)


def cast_flash_normal_attack_4_hit_1(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_4_hit_1', level, level_mode)


def cast_flash_normal_attack_4_hit_2(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_normal_attack_4_hit_2', level, level_mode)


def cast_flash_charged_attack_hit(*, level: int = 10, level_mode='base') -> SkillAction:
    return _action('flash_charged_attack_hit', level, level_mode)


__all__ += ['cast_normal_attack_3_hit_1', 'cast_normal_attack_3_hit_2', 'cast_charged_attack_hit', 'cast_flash_normal_attack_3_hit_1', 'cast_flash_normal_attack_3_hit_2', 'cast_flash_normal_attack_4_hit_1', 'cast_flash_normal_attack_4_hit_2', 'cast_flash_charged_attack_hit']
