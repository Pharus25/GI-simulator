"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        "dori",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    for name in (
        "skill_cooldown",
        "burst_heal_percent",
        "burst_heal_flat",
        "burst_energy_regen",
        "burst_duration",
        "burst_cooldown",
        "burst_energy",
    ):
        value = DEFINITION.named_parameter(name, 10, directory=directory)
        if value <= 0:
            raise ValueError(f"dori.{name} must be positive, got {value!r}")
    if DEFINITION.named_parameter("burst_energy", 10, directory=directory) != 80:
        raise ValueError("dori.burst_energy must be 80")
