"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    BURST_ARROW_COUNT,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'amber',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ('skill_cooldown', DEFINITION.named_parameter('skill_cooldown', 1, directory=directory), 15.0),
        ('burst_duration', DEFINITION.named_parameter('burst_duration', 1, directory=directory), 2.0),
        ('burst_cooldown', DEFINITION.named_parameter('burst_cooldown', 1, directory=directory), 12.0),
        ('burst_energy', DEFINITION.named_parameter('burst_energy', 1, directory=directory), float(ENERGY_MAX)),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f'amber {label} mismatch: expected {expected}, got {actual}')
    arrow_lv1 = DEFINITION.parameter('combat3', 'param1', 1, directory=directory)
    total_lv1 = DEFINITION.named_parameter('burst_total_ratio', 1, directory=directory)
    if not math.isclose(total_lv1, arrow_lv1 * BURST_ARROW_COUNT, rel_tol=0.0, abs_tol=1e-3):
        raise ValueError(f'amber burst_total_ratio mismatch: expected {arrow_lv1 * BURST_ARROW_COUNT}, got {total_lv1}')
