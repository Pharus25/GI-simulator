"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A4_MASTERY_RATIO,
                         C1_MASTERY, C1_DURATION, C2_MASTERY_RATIO, C2_INTERVAL, C4_ENERGY, C4_INTERVAL, C6_DURATION,
                         C6_BONUS, C6_GLEAM_BONUS)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'aino {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'aino {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'aino {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['aino']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('skill cooldown', skill['param3'], None), ('burst duration', burst['param2'], None),
                                 ('burst cooldown', burst['param3'], None), ('burst energy', burst['param4'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('aino', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/aino.json', directory)
    _mentions(talents, 'passive1', ('月兆·满辉', '更短的间隔'))
    _mentions(talents, 'passive2', (f'元素精通的{A4_MASTERY_RATIO}%',))
    _mentions(talents, 'passive3', ('月兆将会上升一级',))
    cons = read_json('ChineseSimplified/constellations/aino.json', directory)
    _mentions(cons, 'c1', (f'{C1_MASTERY}点', f'{C1_DURATION}秒', '无法叠加'))
    _mentions(cons, 'c2', ('攻击力的25%', f'元素精通的{C2_MASTERY_RATIO}%', f'{C2_INTERVAL}秒', '视为元素爆发伤害'))
    _mentions(cons, 'c4', (f'{C4_ENERGY}点元素能量', f'{C4_INTERVAL}秒'))
    _mentions(cons, 'c6', (f'{C6_DURATION}秒', f'{C6_BONUS}%', f'{C6_GLEAM_BONUS}%', '感电、绽放、月感电、月绽放、月结晶'))
