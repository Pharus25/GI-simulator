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
        'diona',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ('skill_tap_cooldown', DEFINITION.named_parameter('skill_tap_cooldown', 1, directory=directory), 6.0),
        ('skill_hold_cooldown', DEFINITION.named_parameter('skill_hold_cooldown', 1, directory=directory), 15.0),
        ('burst_cooldown', DEFINITION.named_parameter('burst_cooldown', 1, directory=directory), 20.0),
        ('burst_energy', DEFINITION.named_parameter('burst_energy', 1, directory=directory), float(ENERGY_MAX)),
        ('burst_duration', DEFINITION.named_parameter('burst_duration', 1, directory=directory), 12.0),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f'diona {label} mismatch: expected {expected}, got {actual}')
