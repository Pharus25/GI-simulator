"""固定上游数据的参数与规则校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_skill_arrays, validate_character_names
from .definition import DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, SUBTLETY_CAP, FLASH_DURATION_SECONDS

def validate_data(directory):
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['skirk']
    validate_skill_arrays({**{f'e_{key}': value for key, value in values['combat2'].items()},
                           **{f'q_{key}': value for key, value in values['combat3'].items()}})
    validate_character_names('skirk', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    if set(values['combat2']['param14']) != {SUBTLETY_CAP}:
        raise ValueError('Skirk subtlety cap changed upstream; update SUBTLETY_CAP')
    if set(values['combat2']['param13']) != {FLASH_DURATION_SECONDS}:
        raise ValueError('Skirk flash duration changed upstream; update FLASH_DURATION_FRAMES')
    if len(set(values['combat2']['param15'])) != 1:
        raise ValueError('Skirk skill cooldown now varies by level; review battle cooldown')
