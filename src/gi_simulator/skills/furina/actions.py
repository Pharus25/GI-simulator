"""Furina skill definitions; explicit actions, without automatic scheduling."""

from .definition import DEFINITION


def damage(key, level=10, level_mode='base'):
    return DEFINITION.damage(key, level, level_mode)


def action(key, level=10, level_mode="base"):
    return DEFINITION.action(key, level, level_mode)


def normal_attack_1(*, level=10, level_mode="base"):
    return damage("normal_attack_1", level, level_mode)


def normal_attack_2(*, level=10, level_mode="base"):
    return damage("normal_attack_2", level, level_mode)


def normal_attack_3(*, level=10, level_mode="base"):
    return damage("normal_attack_3", level, level_mode)


def normal_attack_4(*, level=10, level_mode="base"):
    return damage("normal_attack_4", level, level_mode)


def charged_attack(*, level=10, level_mode="base"):
    return damage("charged_attack", level, level_mode)


def plunge_collision(*, level=10, level_mode="base"):
    return damage("plunge_collision", level, level_mode)


def low_plunge(*, level=10, level_mode="base"):
    return damage("low_plunge", level, level_mode)


def high_plunge(*, level=10, level_mode="base"):
    return damage("high_plunge", level, level_mode)


def arkhe(*, level=10, level_mode="base"):
    return damage("arkhe", level, level_mode)


def skill_initial(*, level=10, level_mode="base"):
    return damage("skill_initial", level, level_mode)


def usher(*, level=10, level_mode="base"):
    return damage("usher", level, level_mode)


def chevalmarin(*, level=10, level_mode="base"):
    return damage("chevalmarin", level, level_mode)


def crabaletta(*, level=10, level_mode="base"):
    return damage("crabaletta", level, level_mode)


def burst(*, level=10, level_mode="base"):
    return damage("burst", level, level_mode)


def cast_normal_attack_1(*, level=10, level_mode="base"):
    return action("normal_attack_1", level, level_mode)


def cast_normal_attack_2(*, level=10, level_mode="base"):
    return action("normal_attack_2", level, level_mode)


def cast_normal_attack_3(*, level=10, level_mode="base"):
    return action("normal_attack_3", level, level_mode)


def cast_normal_attack_4(*, level=10, level_mode="base"):
    return action("normal_attack_4", level, level_mode)


def cast_charged_attack(*, level=10, level_mode="base"):
    return action("charged_attack", level, level_mode)


def cast_plunge_collision(*, level=10, level_mode="base"):
    return action("plunge_collision", level, level_mode)


def cast_low_plunge(*, level=10, level_mode="base"):
    return action("low_plunge", level, level_mode)


def cast_high_plunge(*, level=10, level_mode="base"):
    return action("high_plunge", level, level_mode)


def cast_arkhe(*, level=10, level_mode="base"):
    return action("arkhe", level, level_mode)


def cast_skill(*, level=10, level_mode="base"):
    return action("skill", level, level_mode)


def cast_usher(*, level=10, level_mode="base"):
    return action("usher", level, level_mode)


def cast_chevalmarin(*, level=10, level_mode="base"):
    return action("chevalmarin", level, level_mode)


def cast_crabaletta(*, level=10, level_mode="base"):
    return action("crabaletta", level, level_mode)


def cast_burst(*, level=10, level_mode="base"):
    return action("burst", level, level_mode)


def cast_singer_tick(*, level=10, level_mode="base"):
    return action("singer_tick", level, level_mode)


def cast_passive_tick(*, level=10, level_mode="base"):
    return action("passive_tick", level, level_mode)


def cast_c6_healing_tick(*, level=10, level_mode="base"):
    return action("c6_healing_tick", level, level_mode)
