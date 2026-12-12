"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import (
    BURST_FLAG_MAX_STACKS,
    BURST_FLAG_DURATION,
    CONSTELLATION_NAMES,
    DEFINITION,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'yunjin',
        directory,
        talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES,
        terms=TERMS,
    )
    if DEFINITION.parameter('combat3', 'param3', 10, directory=directory) != BURST_FLAG_DURATION:
        raise ValueError('Yunjin burst duration changed in upstream data')
    if int(DEFINITION.parameter('combat3', 'param6', 10, directory=directory)) != BURST_FLAG_MAX_STACKS:
        raise ValueError('Yunjin burst stacks changed in upstream data')
    if DEFINITION.parameter('combat2', 'param6', 10, directory=directory) != 9:
        raise ValueError('Yunjin skill cooldown changed in upstream data')
