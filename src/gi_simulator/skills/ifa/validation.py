"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import (BURST_NAME, CONSTELLATION_NAMES, DEFINITION, NIGHTSOUL_MAX, SKILL_NAME, TALENT_NAMES,
                         TERMS)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names('ifa', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    assert DEFINITION.named_parameter('nightsoul_max', 10, directory=directory) == NIGHTSOUL_MAX
    assert DEFINITION.named_parameter('skill_cooldown', 10, directory=directory) == 7.5
    assert DEFINITION.named_parameter('burst_cooldown', 10, directory=directory) == 15
    assert DEFINITION.named_parameter('burst_energy', 10, directory=directory) == 60
    assert DEFINITION.named_parameter('tonic_shot_heal_em', 10, directory=directory) > 0
    assert DEFINITION.named_parameter('tonic_shot_heal_flat', 10, directory=directory) > 0
    assert SKILL_NAME and BURST_NAME
