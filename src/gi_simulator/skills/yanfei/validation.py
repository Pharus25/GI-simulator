"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    BASE_MAX_SEALS,
    BURST_DURATION,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    SEAL_DURATION,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        "yanfei",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ("seal_duration", DEFINITION.named_parameter("seal_duration", 10, directory=directory), SEAL_DURATION),
        ("seal_stam_reduction", DEFINITION.named_parameter("seal_stam_reduction", 10, directory=directory), 0.15),
        ("skill_cooldown", DEFINITION.named_parameter("skill_cooldown", 10, directory=directory), 9.0),
        ("burst_duration", DEFINITION.named_parameter("burst_duration", 10, directory=directory), BURST_DURATION),
        ("burst_seal_interval", DEFINITION.named_parameter("burst_seal_interval", 10, directory=directory), 1.0),
        ("burst_cooldown", DEFINITION.named_parameter("burst_cooldown", 10, directory=directory), 20.0),
        ("burst_energy", DEFINITION.named_parameter("burst_energy", 10, directory=directory), float(ENERGY_MAX)),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f"yanfei {label} mismatch: expected {expected}, got {actual}")
    if not (0 < DEFINITION.named_parameter("burst_charged_bonus", 10, directory=directory) < 1):
        raise ValueError("yanfei burst_charged_bonus out of expected range")
    if BASE_MAX_SEALS != 3:
        raise ValueError("Expected Yanfei base max Scarlet Seals to be 3")
