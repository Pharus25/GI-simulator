"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, BURST_EXTENSION,
                         A1_DURATION, A1_DEFENSE_RATIO, A4_GEO_DEFENSE, A4_HYDRO_MASTERY, LUNAR_BASE_PER_100,
                         LUNAR_BASE_MAX, C1_RADIANCE, C1_STRIDES, C1_BONUS, C2_BONUS, C2_DEFENSE_RATIO, C4_RATIO,
                         C6_RATE, C6_ELEVATION_PER_POINT, C6_DURATION, PHASE_NAME, STRIDE_NAME)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'zibai {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'zibai {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'zibai {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['zibai']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('phase duration', skill['param4'], None),
                                 ('skill cooldown', skill['param5'], None),
                                 ('burst cooldown', burst['param3'], None),
                                 ('burst energy', burst['param4'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('zibai', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/zibai.json', directory)
    _mentions(talents, 'combat2', ('无法被附魔覆盖的岩元素伤害', '月兆·满辉', '第四段攻击将额外造成一次岩元素伤害',
                                   '视为月结晶反应伤害'))
    _mentions(talents, 'combat3', ('两次岩元素伤害', '第二段伤害视为月结晶反应伤害', f'{BURST_EXTENSION:g}秒',
                                   PHASE_NAME))
    _mentions(talents, 'passive1', ('月笼谐奏', f'{A1_DURATION}秒', f'{A1_DEFENSE_RATIO}%', STRIDE_NAME))
    _mentions(talents, 'passive2', (f'{A4_GEO_DEFENSE}%', f'{A4_HYDRO_MASTERY}点'))
    _mentions(talents, 'passive3', ('转为触发月结晶反应', f'{LUNAR_BASE_PER_100:g}%', f'{LUNAR_BASE_MAX}%',
                                    '月兆将会上升一级'))
    cons = read_json('ChineseSimplified/constellations/zibai.json', directory)
    _mentions(cons, 'c1', (f'{C1_RADIANCE}点', f'{C1_STRIDES}次', f'{C1_BONUS}%'))
    _mentions(cons, 'c2', (f'{C2_BONUS}%', f'{C2_DEFENSE_RATIO}%', '月兆·满辉'))
    _mentions(cons, 'c4', ('连击段数不会重置', f'{C4_RATIO}%'))
    _mentions(cons, 'c6', (f'{C6_RATE}%', '消耗所有', f'{C6_ELEVATION_PER_POINT:g}%', f'{C6_DURATION}秒内'))
