"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import (
    CONSTELLATION_NAMES,
    DEFINITION,
    ENERGY_MAX,
    QIMOU_DURATION,
    TALENT_NAMES,
    TERMS,
)


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'lohen', directory, talents=TALENT_NAMES,
        constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    params = read_json('stats/talents.json', directory)['lohen']
    assert params['combat2']['param12'][0] == QIMOU_DURATION
    assert params['combat2']['param13'][0] == 17
    assert params['combat2']['param14'][0] == 17
    assert params['combat2']['param15'][0] == 10
    assert params['combat2']['param16'][0] == 20
    assert abs(params['combat2']['param18'][0] - 0.004) < 1e-9
    assert params['combat2']['param19'][0] == 18
    assert abs(params['combat3']['param2'][0] - 0.004) < 1e-9
    assert params['combat3']['param3'][0] == 15
    assert params['combat3']['param4'][0] == ENERGY_MAX
