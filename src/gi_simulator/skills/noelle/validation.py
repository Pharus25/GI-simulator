"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        "noelle",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if DEFINITION.named_parameter("skill_duration", 10, directory=directory) != 12:
        raise ValueError("noelle skill_duration changed from 12s")
    if DEFINITION.named_parameter("skill_cooldown", 10, directory=directory) != 24:
        raise ValueError("noelle skill_cooldown changed from 24s")
    if DEFINITION.named_parameter("burst_duration", 10, directory=directory) != 15:
        raise ValueError("noelle burst_duration changed from 15s")
    if DEFINITION.named_parameter("burst_cooldown", 10, directory=directory) != 15:
        raise ValueError("noelle burst_cooldown changed from 15s")
    if DEFINITION.named_parameter("burst_energy", 10, directory=directory) != 60:
        raise ValueError("noelle burst_energy changed from 60")
    if not (0 < DEFINITION.named_parameter("heal_chance", 10, directory=directory) <= 1):
        raise ValueError("noelle heal_chance out of expected range")
