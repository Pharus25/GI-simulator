"""Vodyanitsa's single components and explicit actions, backed by pinned data."""

from .definition import DEFINITION


def damage(key, level=10, level_mode='base'):
    return DEFINITION.damage(key, level, level_mode)


def action(key, level=10, level_mode='base'):
    if key not in {*DEFINITION.components, 'skill', 'healing_tick'}:
        raise ValueError(f'Unsupported Vodyanitsa action: {key}')
    return DEFINITION.action(key, level, level_mode)


def normal_attack_1(*, level=10, level_mode='base'): return damage('normal_attack_1', level, level_mode)
def normal_attack_2(*, level=10, level_mode='base'): return damage('normal_attack_2', level, level_mode)
def normal_attack_3(*, level=10, level_mode='base'): return damage('normal_attack_3', level, level_mode)
def normal_attack_4(*, level=10, level_mode='base'): return damage('normal_attack_4', level, level_mode)
def charged_attack(*, level=10, level_mode='base'): return damage('charged_attack', level, level_mode)
def plunge_collision(*, level=10, level_mode='base'): return damage('plunge_collision', level, level_mode)
def low_plunge(*, level=10, level_mode='base'): return damage('low_plunge', level, level_mode)
def high_plunge(*, level=10, level_mode='base'): return damage('high_plunge', level, level_mode)
def skill_initial(*, level=10, level_mode='base'): return damage('skill_initial', level, level_mode)
def horn_tick(*, level=10, level_mode='base'): return damage('horn_tick', level, level_mode)
def burst(*, level=10, level_mode='base'): return damage('burst', level, level_mode)
def cast_normal_attack_1(*, level=10, level_mode='base'): return action('normal_attack_1', level, level_mode)
def cast_normal_attack_2(*, level=10, level_mode='base'): return action('normal_attack_2', level, level_mode)
def cast_normal_attack_3(*, level=10, level_mode='base'): return action('normal_attack_3', level, level_mode)
def cast_normal_attack_4(*, level=10, level_mode='base'): return action('normal_attack_4', level, level_mode)
def cast_charged_attack(*, level=10, level_mode='base'): return action('charged_attack', level, level_mode)
def cast_plunge_collision(*, level=10, level_mode='base'): return action('plunge_collision', level, level_mode)
def cast_low_plunge(*, level=10, level_mode='base'): return action('low_plunge', level, level_mode)
def cast_high_plunge(*, level=10, level_mode='base'): return action('high_plunge', level, level_mode)
def cast_skill(*, level=10, level_mode='base'): return action('skill', level, level_mode)
def cast_horn_tick(*, level=10, level_mode='base'): return action('horn_tick', level, level_mode)
def cast_healing_tick(*, level=10, level_mode='base'): return action('healing_tick', level, level_mode)
def cast_burst(*, level=10, level_mode='base'): return action('burst', level, level_mode)
