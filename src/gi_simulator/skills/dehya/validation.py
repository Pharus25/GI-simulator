"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'dehya',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if round(DEFINITION.named_parameter('skill_duration', 1, directory=directory), 4) != 12.0:
        raise ValueError('dehya.skill_duration expected 12.0s')
    if round(DEFINITION.named_parameter('skill_cooldown', 1, directory=directory), 4) != 20.0:
        raise ValueError('dehya.skill_cooldown expected 20.0s')
    if round(DEFINITION.named_parameter('redmanes_blood_cap', 1, directory=directory), 4) != 2.0:
        raise ValueError('dehya.redmanes_blood_cap expected 2.0')
    if round(DEFINITION.named_parameter('burst_duration', 1, directory=directory), 4) != 4.0:
        raise ValueError('dehya.burst_duration expected 4.0s')
    if round(DEFINITION.named_parameter('burst_cooldown', 1, directory=directory), 4) != 18.0:
        raise ValueError('dehya.burst_cooldown expected 18.0s')
    if int(DEFINITION.named_parameter('burst_energy', 1, directory=directory)) != 70:
        raise ValueError('dehya.burst_energy expected 70')
