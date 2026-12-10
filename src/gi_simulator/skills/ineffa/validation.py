"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A4_MASTERY_RATIO,
                         A4_DURATION, LUNAR_BASE_PER_100, LUNAR_BASE_MAX, C1_BONUS_PER_100, C1_BONUS_MAX,
                         C1_DURATION, C4_ENERGY, C4_INTERVAL, C6_INTERVAL)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'ineffa {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'ineffa {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'ineffa {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['ineffa']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('birgitta duration', skill['param5'], None),
                                 ('shield duration', skill['param6'], None),
                                 ('skill cooldown', skill['param7'], None),
                                 ('burst cooldown', burst['param2'], None),
                                 ('burst energy', burst['param3'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('ineffa', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/ineffa.json', directory)
    _mentions(talents, 'passive1', ('雷暴云', '65%', '月感电反应造成的伤害'))
    _mentions(talents, 'passive2', (f'{A4_MASTERY_RATIO}%', f'{A4_DURATION}秒', '当前场上角色'))
    _mentions(talents, 'passive3', ('转为触发月感电', f'{LUNAR_BASE_PER_100:g}%', f'{LUNAR_BASE_MAX}%', '月兆将会上升一级'))
    cons = read_json('ChineseSimplified/constellations/ineffa.json', directory)
    _mentions(cons, 'c1', (f'{C1_DURATION}秒', f'{C1_BONUS_PER_100:g}%', f'{C1_BONUS_MAX}%'))
    _mentions(cons, 'c2', ('300%', '月感电反应造成的伤害', '当前场上角色赋予光流屏障护盾'))
    _mentions(cons, 'c4', (f'{C4_ENERGY}点元素能量', f'{C4_INTERVAL}秒'))
    _mentions(cons, 'c6', ('135%', f'{C6_INTERVAL:g}秒', '载流复合'))
