"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, RAIN_SWORDS,
                         HYDRO_TO_REDUCTION, MAX_EXTRA_REDUCTION, A1_HEAL_HP_PERCENT, A4_HYDRO_BONUS,
                         C2_DURATION_EXTENSION, C2_HYDRO_SHRED, C2_SHRED_DURATION, C6_ENERGY)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'xingqiu {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'xingqiu {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'xingqiu {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['xingqiu']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    _constant(skill['param4'], 'rain screen duration')
    _constant(skill['param5'], 'skill cooldown')
    _constant(burst['param2'], 'burst duration')
    _constant(burst['param3'], 'burst cooldown')
    _constant(burst['param4'], 'burst energy', ENERGY_MAX)
    validate_character_names('xingqiu', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/xingqiu.json', directory)
    _mentions(talents, 'combat2', (f'{RAIN_SWORDS}柄', f'{HYDRO_TO_REDUCTION}%', f'{MAX_EXTRA_REDUCTION}%'))
    _mentions(talents, 'passive1', (f'{A1_HEAL_HP_PERCENT}%',))
    _mentions(talents, 'passive2', (f'{A4_HYDRO_BONUS}%',))
    cons = read_json('ChineseSimplified/constellations/xingqiu.json', directory)
    _mentions(cons, 'c1', ('1柄',))
    _mentions(cons, 'c2', (f'{C2_DURATION_EXTENSION}秒', f'{C2_HYDRO_SHRED}%', f'{C2_SHRED_DURATION}秒'))
    _mentions(cons, 'c4', ('50%',))
    _mentions(cons, 'c6', ('2次', f'{C6_ENERGY}点'))
