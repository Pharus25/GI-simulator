"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_STACKS, A4_THRESHOLD,
                         A4_PER_100, A4_MAX, STELLAR_BASE_PER_100, STELLAR_BASE_MAX, RECAST_WINDOW, C1_EXTRA_STACKS,
                         C2_ATTACK_PER_STACK, C2_SHRED, C4_INTERVAL, C6_ELEVATION, C6_ODETTE_EXTRA)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'odette {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'odette {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'odette {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['odette']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('double duration', skill['param11'], None), ('skill cooldown', skill['param12'], None),
                                 ('coda cooldown', skill['param13'], None), ('dream duration', burst['param4'], None),
                                 ('burst double duration', burst['param5'], None), ('burst cooldown', burst['param6'], None),
                                 ('burst energy', burst['param7'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('odette', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/odette.json', directory)
    _mentions(talents, 'combat2', (f'{RECAST_WINDOW}秒',))
    _mentions(talents, 'passive1', (f'{A1_STACKS}层',))
    _mentions(talents, 'passive2', (f'{A4_THRESHOLD}点', f'{A4_PER_100:g}%', f'{A4_MAX}%'))
    _mentions(talents, 'passive3', (f'{STELLAR_BASE_PER_100:g}%', f'{STELLAR_BASE_MAX}%'))
    cons = read_json('ChineseSimplified/constellations/odette.json', directory)
    _mentions(cons, 'c1', ('300%', '450%', f'{C1_EXTRA_STACKS}层', '每秒2层'))
    _mentions(cons, 'c2', (f'{C2_ATTACK_PER_STACK}%', f'{C2_SHRED}%'))
    _mentions(cons, 'c4', ('50%', '66%', '99%', f'{C4_INTERVAL:g}秒'))
    _mentions(cons, 'c6', (f'{C6_ELEVATION}%', f'{C6_ODETTE_EXTRA}%'))
