"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names
from .definition import CONSTELLATION_NAMES, DEFINITION, TALENT_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names(
        'durin', directory,
        talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS,
    )
    talents = read_json('stats/talents.json', directory)['durin']
    if talents['combat2']['param5'][9] <= 0:
        raise ValueError('Durin skill energy regeneration must be positive')
    if talents['combat2']['param6'][9] != 12.0:
        raise ValueError('Durin skill cooldown must be 12.0s')
    if talents['combat3']['param9'][9] != 20.0 or talents['combat3']['param10'][9] != 20.0:
        raise ValueError('Durin burst duration must be 20.0s')
    if talents['combat3']['param11'][9] != 18.0:
        raise ValueError('Durin burst cooldown must be 18.0s')
