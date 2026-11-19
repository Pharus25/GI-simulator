"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MAX_POWER, OVERDRIVE_EXIT,
                         OFF_FIELD_DECAY_MULTIPLIER, A1_POWER_THRESHOLD, A1_POWER_PER_STACK, A1_MAX_STACKS,
                         A1_DURATION, A4_EM_PER_100_ATK, A4_MAX_EM, C1_STELLAR_BONUS, C4_INTERVAL, C6_ELEVATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'sandrone {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'sandrone {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'sandrone {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['sandrone']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param3'], 'skill cooldown')
    _constant(values['combat3']['param4'], 'burst cooldown')
    _constant(values['combat3']['param5'], 'burst energy', ENERGY_MAX)
    validate_character_names('sandrone', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/sandrone.json', directory)
    _mentions(talents, 'combat1', (f'{MAX_POWER}点', f'{OVERDRIVE_EXIT}点', f'{OFF_FIELD_DECAY_MULTIPLIER}00%'))
    _mentions(talents, 'passive1', (f'{A1_POWER_THRESHOLD}点', '400%', f'{A1_POWER_PER_STACK}点', f'{A1_DURATION}秒',
                                    f'{A1_MAX_STACKS}层', '10%'))
    _mentions(talents, 'passive2', (f'{A4_EM_PER_100_ATK}点', f'{A4_MAX_EM}点'))
    _mentions(talents, 'passive3', ('0.7%', '14%'))
    cons = read_json('ChineseSimplified/constellations/sandrone.json', directory)
    _mentions(cons, 'c1', ('50%', f'{C1_STELLAR_BONUS}%'))
    _mentions(cons, 'c2', ('40%', '20%', '3层'))
    _mentions(cons, 'c4', ('125%', '187.5%', f'{C4_INTERVAL}秒'))
    _mentions(cons, 'c6', ('4段', '100%', '80%', '120%', f'{C6_ELEVATION}%'))
