"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    BURST_COOLDOWN_FRAMES,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    FIELD_DURATION,
    SKILL_COOLDOWN_FRAMES,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        "chongyun",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ("skill_cooldown", DEFINITION.named_parameter("skill_cooldown", 10, directory=directory) * 60.0, float(SKILL_COOLDOWN_FRAMES)),
        ("field_duration", DEFINITION.named_parameter("field_duration", 10, directory=directory), FIELD_DURATION),
        ("burst_cooldown", DEFINITION.named_parameter("burst_cooldown", 10, directory=directory) * 60.0, float(BURST_COOLDOWN_FRAMES)),
        ("burst_energy", DEFINITION.named_parameter("burst_energy", 10, directory=directory), float(ENERGY_MAX)),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f"chongyun {label} mismatch: expected {expected}, got {actual}")
    infuse_1 = DEFINITION.named_parameter("infusion_duration", 1, directory=directory)
    infuse_10 = DEFINITION.named_parameter("infusion_duration", 10, directory=directory)
    infuse_13 = DEFINITION.named_parameter("infusion_duration", 13, directory=directory)
    if not (math.isclose(infuse_1, 2.0, abs_tol=1e-6)
            and math.isclose(infuse_10, 2.9, abs_tol=1e-6)
            and math.isclose(infuse_13, 3.0, abs_tol=1e-6)):
        raise ValueError(f"chongyun infusion_duration unexpected: l1={infuse_1}, l10={infuse_10}, l13={infuse_13}")
