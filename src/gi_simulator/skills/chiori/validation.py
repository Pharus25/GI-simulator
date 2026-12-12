"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names('chiori', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    checks = (
        ('tamoto_duration', DEFINITION.named_parameter('tamoto_duration', 1, directory=directory), 17.0),
        ('tamoto_interval', DEFINITION.named_parameter('tamoto_interval', 1, directory=directory), 3.6),
        ('skill_cooldown', DEFINITION.named_parameter('skill_cooldown', 1, directory=directory), 16.0),
        ('burst_cooldown', DEFINITION.named_parameter('burst_cooldown', 1, directory=directory), 13.5),
        ('burst_energy', DEFINITION.named_parameter('burst_energy', 1, directory=directory), 50.0),
    )
    for name, actual, expected in checks:
        if abs(actual - expected) > 1e-6:
            raise ValueError(f'chiori parameter {name} changed: {actual} != {expected}')
