"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'travelercryo',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    expected = {
        'charged_stamina': 20.0,
        'skill_cooldown': 15.0,
        'skill_duration': 12.0,
        'burst_hits': 3.0,
        'burst_extra_hits': 2.0,
        'burst_max_stacks': 8.0,
        'burst_cooldown': 15.0,
        'burst_energy': 60.0,
    }
    for name, value in expected.items():
        actual = DEFINITION.named_parameter(name, 10, directory=directory)
        if actual != value:
            raise ValueError(f'travelercryo {name} expected {value}, got {actual}')
