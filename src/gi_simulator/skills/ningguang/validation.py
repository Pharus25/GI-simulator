"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    A4_DURATION,
    A4_GEO_DMG_BONUS,
    CONSTELLATION_NAMES,
    DEFINITION,
    SCREEN_DURATION,
    SKILL_CD_FRAMES,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        "ningguang",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    checks = (
        ("skill_cd", DEFINITION.named_parameter("skill_cd", 10, directory=directory) * 60.0, float(SKILL_CD_FRAMES)),
        ("burst_cd", DEFINITION.named_parameter("burst_cd", 10, directory=directory) * 60.0, float(SKILL_CD_FRAMES)),
        ("burst_energy", DEFINITION.named_parameter("burst_energy", 10, directory=directory), 40.0),
    )
    for label, actual, expected in checks:
        if not math.isclose(actual, expected, rel_tol=0.0, abs_tol=1e-6):
            raise ValueError(f"ningguang {label} mismatch: expected {expected}, got {actual}")
    if not (0 < DEFINITION.named_parameter("skill_hp_ratio", 10, directory=directory) < 1):
        raise ValueError("ningguang skill_hp_ratio out of expected range")
    if SCREEN_DURATION != 30.0:
        raise ValueError("Expected Jade Screen duration to be 30s")
    if A4_GEO_DMG_BONUS != 12.0 or A4_DURATION != 10.0:
        raise ValueError("Expected Ningguang A4 bonus/duration to be 12% / 10s")
