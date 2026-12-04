"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    CONSTELLATION_NAMES,
    DEFINITION,
    NIGHTSOUL_MAX,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json("stats/talents.json", directory)["varesa"]
    if set(values["combat2"]["param4"]) != {NIGHTSOUL_MAX}:
        raise ValueError("varesa nightsoul maximum changed upstream")
    validate_character_names(
        "varesa",
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
