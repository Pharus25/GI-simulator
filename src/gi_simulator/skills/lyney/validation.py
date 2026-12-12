"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'lyney',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ('prop_hp_cost', DEFINITION.named_parameter('prop_hp_cost', 1, directory=directory), 0.2),
        ('hat_duration', DEFINITION.named_parameter('hat_duration', 1, directory=directory), 4.0),
        ('thorn_interval', DEFINITION.named_parameter('thorn_interval', 1, directory=directory), 6.0),
        ('skill_heal_per_stack', DEFINITION.named_parameter('skill_heal_per_stack', 1, directory=directory), 0.2),
        ('skill_cooldown', DEFINITION.named_parameter('skill_cooldown', 1, directory=directory), 15.0),
        ('burst_duration', DEFINITION.named_parameter('burst_duration', 1, directory=directory), 3.0),
        ('burst_cooldown', DEFINITION.named_parameter('burst_cooldown', 1, directory=directory), 15.0),
        ('burst_energy', DEFINITION.named_parameter('burst_energy', 1, directory=directory), float(ENERGY_MAX)),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f'lyney {label} mismatch: expected {expected}, got {actual}')
