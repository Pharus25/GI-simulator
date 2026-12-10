"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_CRIT_RATE, A1_DURATION,
                         A4_CRYO_BONUS, C1_SHRED, C1_DURATION, C1_ENERGY, C4_BONUS, C4_INTERVAL, C4_MAX, C4_LINGER,
                         C6_DURATION)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'ganyu {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['ganyu']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param4']) != {ENERGY_MAX}:
        raise ValueError('ganyu burst energy changed upstream')
    validate_character_names('ganyu', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/ganyu.json', directory)
    _mentions(talents, 'passive1', (f'{A1_DURATION}秒', f'暴击率提高{A1_CRIT_RATE}%'))
    _mentions(talents, 'passive2', (f'{A4_CRYO_BONUS}%冰元素伤害加成',))
    cons = read_json('ChineseSimplified/constellations/ganyu.json', directory)
    _mentions(cons, 'c1', (f'{C1_SHRED}%', f'{C1_DURATION}秒', f'{C1_ENERGY}点元素能量'))
    _mentions(cons, 'c2', ('增加1次',))
    _mentions(cons, 'c4', (f'初始为{C4_BONUS}%', f'每{C4_INTERVAL}秒提升{C4_BONUS}%', f'至多提升至{C4_MAX}%',
                           f'至多持续{C4_LINGER}秒'))
    _mentions(cons, 'c6', (f'{C6_DURATION}秒',))
