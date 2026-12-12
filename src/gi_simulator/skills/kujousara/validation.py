"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'kujousara',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    for name in (
        'atk_bonus_ratio',
        'atk_bonus_duration',
        'skill_cooldown',
        'burst_cooldown',
        'burst_energy',
    ):
        value = DEFINITION.named_parameter(name, 10, directory=directory)
        if value <= 0:
            raise ValueError(f'kujousara.{name} must be positive, got {value!r}')
