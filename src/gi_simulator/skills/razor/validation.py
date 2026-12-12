"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    SIGIL_DURATION,
    SIGIL_ENERGY,
    SIGIL_ER_PERCENT,
    SKILL_HOLD_CD_FRAMES,
    SKILL_PRESS_CD_FRAMES,
    BURST_COOLDOWN_FRAMES,
    BURST_DURATION_FRAMES,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'razor',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ('sigil_er_percent', DEFINITION.named_parameter('sigil_er_percent', 1, directory=directory) * 100.0, SIGIL_ER_PERCENT),
        ('sigil_energy', DEFINITION.named_parameter('sigil_energy', 1, directory=directory), SIGIL_ENERGY),
        ('sigil_duration', DEFINITION.named_parameter('sigil_duration', 1, directory=directory), SIGIL_DURATION),
        ('skill_press_cooldown', DEFINITION.named_parameter('skill_press_cooldown', 1, directory=directory) * 60.0, float(SKILL_PRESS_CD_FRAMES)),
        ('skill_hold_cooldown', DEFINITION.named_parameter('skill_hold_cooldown', 1, directory=directory) * 60.0, float(SKILL_HOLD_CD_FRAMES)),
        ('burst_duration', DEFINITION.named_parameter('burst_duration', 1, directory=directory) * 60.0, float(BURST_DURATION_FRAMES)),
        ('burst_cooldown', DEFINITION.named_parameter('burst_cooldown', 1, directory=directory) * 60.0, float(BURST_COOLDOWN_FRAMES)),
        ('burst_energy', DEFINITION.named_parameter('burst_energy', 1, directory=directory), float(ENERGY_MAX)),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f'razor {label} mismatch: expected {expected}, got {actual}')
