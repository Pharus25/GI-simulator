"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'gaming',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if round(DEFINITION.named_parameter('skill_hp_cost', 10, directory=directory) * 100) != 15:
        raise ValueError('gaming skill_hp_cost unexpected')
    if DEFINITION.named_parameter('skill_cooldown', 10, directory=directory) != 6:
        raise ValueError('gaming skill_cooldown unexpected')
    if round(DEFINITION.named_parameter('burst_heal_percent', 10, directory=directory) * 100) != 30:
        raise ValueError('gaming burst_heal_percent unexpected')
    if DEFINITION.named_parameter('burst_duration', 10, directory=directory) != 12:
        raise ValueError('gaming burst_duration unexpected')
    if DEFINITION.named_parameter('burst_cooldown', 10, directory=directory) != 15:
        raise ValueError('gaming burst_cooldown unexpected')
