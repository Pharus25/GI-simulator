"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'travelergeo',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
    )
    expected = {
        'charged_stamina': 20.0,
        'meteorite_duration': 30.0,
        'skill_cooldown': 8.0,
        'wall_duration': 15.0,
        'burst_cooldown': 15.0,
        'burst_energy': 60.0,
    }
    for name, value in expected.items():
        actual = DEFINITION.named_parameter(name, 10, directory=directory)
        if actual != value:
            raise ValueError(f'travelergeo {name} expected {value}, got {actual}')
