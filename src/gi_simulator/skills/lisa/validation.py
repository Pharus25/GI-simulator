"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, read_skill_parameters, validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, ENERGY_MAX, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names("lisa", directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    values = read_json("stats/talents.json", directory)["lisa"]
    if values["combat2"]["param7"][0] != 1.0:
        raise ValueError("Expected Lisa skill press cooldown to be 1.0s")
    if values["combat2"]["param5"][0] != 16.0:
        raise ValueError("Expected Lisa skill hold cooldown to be 16.0s")
    if values["combat3"]["param2"][0] != 15.0:
        raise ValueError("Expected Lisa burst duration to be 15.0s")
    if values["combat3"]["param3"][0] != 20.0:
        raise ValueError("Expected Lisa burst cooldown to be 20.0s")
    if values["combat3"]["param4"][0] != ENERGY_MAX:
        raise ValueError(f"Expected Lisa burst energy={ENERGY_MAX}")
    # 同时确认 read_skill_parameters 可正常读取
    read_skill_parameters("lisa", directory)
