"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'travelerelectro',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    expected = {
        'charged_stamina': 20.0,
        'amulet_duration': 15.0,
        'skill_er_bonus': 0.2,
        'skill_er_duration': 6.0,
        'skill_cooldown': 13.5,
        'burst_duration': 12.0,
        'burst_cooldown': 20.0,
        'burst_energy': 80.0,
    }
    for name, value in expected.items():
        actual = DEFINITION.named_parameter(name, 10, directory=directory)
        if actual != value:
            raise ValueError(f'travelerelectro {name} expected {value}, got {actual}')
