"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    CONSTELLATION_NAMES,
    DEFINITION,
    NIGHTSOUL_MAX,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        "iansan",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if DEFINITION.named_parameter("nightsoul_max", 10, directory=directory) != NIGHTSOUL_MAX:
        raise ValueError("iansan nightsoul_max mismatch")
    if DEFINITION.named_parameter("skill_cooldown", 10, directory=directory) != 16:
        raise ValueError("iansan skill_cooldown mismatch")
    if DEFINITION.named_parameter("burst_cooldown", 10, directory=directory) != 18:
        raise ValueError("iansan burst_cooldown mismatch")
    if DEFINITION.named_parameter("burst_energy", 10, directory=directory) != 70:
        raise ValueError("iansan burst_energy mismatch")
    if DEFINITION.named_parameter("burst_duration", 10, directory=directory) != 12:
        raise ValueError("iansan burst_duration mismatch")
