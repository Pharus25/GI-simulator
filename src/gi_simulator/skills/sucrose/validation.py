"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_COOLDOWN,
                         BURST_DURATION, A1_MASTERY, A1_DURATION, A4_MASTERY_RATIO, A4_DURATION, C2_EXTENSION,
                         C4_HITS, C4_MIN_REDUCTION, C4_MAX_REDUCTION, C4_COUNT_INTERVAL, C6_BONUS)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'sucrose {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'sucrose {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'sucrose {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['sucrose']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param2'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param3'], 'burst duration', BURST_DURATION)
    _constant(values['combat3']['param4'], 'burst cooldown')
    _constant(values['combat3']['param5'], 'burst energy', ENERGY_MAX)
    validate_character_names('sucrose', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/sucrose.json', directory)
    _mentions(talents, 'combat3', ('水元素/火元素/冰元素/雷元素', '仅会发生一次'))
    _mentions(talents, 'passive1', ('星扩散', '不包括砂糖自己', f'{A1_MASTERY}', f'{A1_DURATION}秒'))
    _mentions(talents, 'passive2', (f'{A4_MASTERY_RATIO * 100:g}%', '不包括砂糖自己', f'{A4_DURATION}秒'))
    cons = read_json('ChineseSimplified/constellations/sucrose.json', directory)
    _mentions(cons, 'c1', ('增加1次',))
    _mentions(cons, 'c2', (f'{C2_EXTENSION}秒',))
    _mentions(cons, 'c4', (f'{C4_HITS}次', f'{C4_MIN_REDUCTION}-{C4_MAX_REDUCTION}秒', f'{C4_COUNT_INTERVAL}秒'))
    _mentions(cons, 'c6', (f'{C6_BONUS}%', '技能持续时间内'))
