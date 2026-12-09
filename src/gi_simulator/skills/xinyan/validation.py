"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'xinyan',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ('shield_duration', DEFINITION.named_parameter('shield_duration', 10, directory=directory), 12.0),
        ('skill_cooldown', DEFINITION.named_parameter('skill_cooldown', 10, directory=directory), 18.0),
        ('burst_cooldown', DEFINITION.named_parameter('burst_cooldown', 10, directory=directory), 15.0),
        ('burst_energy', DEFINITION.named_parameter('burst_energy', 10, directory=directory), 60.0),
        ('burst_duration', DEFINITION.named_parameter('burst_duration', 10, directory=directory), 2.0),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f'xinyan {label} mismatch: expected {expected}, got {actual}')
