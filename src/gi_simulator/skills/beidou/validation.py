"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    BURST_COOLDOWN_FRAMES,
    BURST_DURATION,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    SKILL_COOLDOWN_FRAMES,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        "beidou",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ("skill_cooldown", DEFINITION.named_parameter("skill_cooldown", 10, directory=directory) * 60.0, float(SKILL_COOLDOWN_FRAMES)),
        ("burst_duration", DEFINITION.named_parameter("burst_duration", 10, directory=directory), BURST_DURATION),
        ("burst_cooldown", DEFINITION.named_parameter("burst_cooldown", 10, directory=directory) * 60.0, float(BURST_COOLDOWN_FRAMES)),
        ("burst_energy", DEFINITION.named_parameter("burst_energy", 10, directory=directory), float(ENERGY_MAX)),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f"beidou {label} mismatch: expected {expected}, got {actual}")
    if not (0 < DEFINITION.named_parameter("burst_dmg_reduction", 10, directory=directory) < 1):
        raise ValueError("beidou burst_dmg_reduction out of expected range")
    if DEFINITION.named_parameter("skill_hit_bonus", 10, directory=directory) <= 0:
        raise ValueError("beidou skill_hit_bonus must be positive")
