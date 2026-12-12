"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'lynette',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    expected = {
        'charged_stamina': 20.0,
        'skill_heal_percent': 0.25,
        'skill_drain_percent': 0.06,
        'skill_cooldown': 12.0,
        'skill_blade_interval': 10.0,
        'skill_hold_max_duration': 2.5,
        'burst_duration': 12.0,
        'burst_cooldown': 18.0,
        'burst_energy': 70.0,
    }
    for name, value in expected.items():
        actual = DEFINITION.named_parameter(name, 10, directory=directory)
        if actual != value:
            raise ValueError(f'lynette {name} expected {value}, got {actual}')
