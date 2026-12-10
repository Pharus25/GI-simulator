"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    BURST_DURATION_SECONDS,
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'yaoyao',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    energy = DEFINITION.named_parameter('burst_energy', 1, directory=directory)
    if int(energy) != ENERGY_MAX:
        raise ValueError(f'yaoyao burst_energy mismatch: {energy} != {ENERGY_MAX}')
    burst_dur = DEFINITION.named_parameter('burst_duration', 1, directory=directory)
    if abs(float(burst_dur) - BURST_DURATION_SECONDS) > 1e-6:
        raise ValueError(f'yaoyao burst_duration mismatch: {burst_dur} != {BURST_DURATION_SECONDS}')
