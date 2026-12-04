"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    BUBBLE_TIER_BONUS,
    CONSTELLATION_NAMES,
    DEFINITION,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'sigewinne',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if DEFINITION.named_parameter('final_heal_percent', 10, directory=directory) != 0.5:
        raise ValueError('Sigewinne final bounce healing must be 50% Max HP')
    if DEFINITION.named_parameter('skill_cooldown', 10, directory=directory) != 18.0:
        raise ValueError('Sigewinne skill cooldown must be 18s')
    if DEFINITION.named_parameter('burst_energy', 10, directory=directory) != 70:
        raise ValueError('Sigewinne burst energy cost must be 70')
    if DEFINITION.named_parameter('burst_duration', 10, directory=directory) != 2.5:
        raise ValueError('Sigewinne burst duration must be 2.5s')
    if BUBBLE_TIER_BONUS <= 0:
        raise ValueError('Bubble tier bonus must be positive')
