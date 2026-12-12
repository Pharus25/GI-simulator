"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'charlotte',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    for name in (
        'charged_stamina', 'spiritbreath_interval',
        'snappy_interval', 'snappy_duration',
        'focused_interval', 'focused_duration',
        'skill_press_cooldown', 'skill_hold_cooldown',
        'burst_heal_percent', 'burst_heal_flat',
        'kamera_heal_percent', 'kamera_heal_flat',
        'burst_duration', 'burst_cooldown', 'burst_energy',
    ):
        value = DEFINITION.named_parameter(name, 10, directory=directory)
        if value <= 0:
            raise ValueError(f'charlotte.{name} must be positive, got {value!r}')
