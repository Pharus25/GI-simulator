"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SYMPHONY_WINDOW, A1_BONUS,
                         A4_RATIO, A4_CAP, C4_A4_RATIO, C4_A4_CAP, C4_ATTACK, LUNAR_BASE_PER_100, LUNAR_BASE_MAX,
                         C1_SPEARSTORM_COOLDOWN, C1_ENERGY, C1_INTERVAL, C2_WINDOW, C2_SHRED, C2_SHRED_DURATION,
                         C6_ELEVATION, C6_PARTY_ELEVATION)

SYMPHONY_ENERGY = 30


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'flins {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'flins {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'flins {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['flins']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('spearstorm cooldown', skill['param8'], None),
                                 ('flame duration', skill['param9'], None),
                                 ('skill cooldown', skill['param10'], None),
                                 ('burst energy', burst['param4'], ENERGY_MAX),
                                 ('burst cooldown', burst['param5'], None),
                                 ('symphony energy', burst['param8'], SYMPHONY_ENERGY)):
        _constant(data, name, expected)
    validate_character_names('flins', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/flins.json', directory)
    _mentions(talents, 'combat2', ('无法被附魔覆盖的雷元素伤害', '无法进行下落攻击', f'{SYMPHONY_WINDOW}秒内',
                                   '不会受到其他效果影响'))
    _mentions(talents, 'combat3', ('2次中间段', '若附近存在雷暴云', '额外造成2次中间段', '额外造成一次'))
    _mentions(talents, 'passive1', ('月兆·满辉', f'{A1_BONUS}%'))
    _mentions(talents, 'passive2', (f'{A4_RATIO}%', f'{A4_CAP}点'))
    _mentions(talents, 'passive3', ('转为触发月感电', f'{LUNAR_BASE_PER_100:g}%', f'{LUNAR_BASE_MAX}%', '月兆将会上升一级'))
    cons = read_json('ChineseSimplified/constellations/flins.json', directory)
    _mentions(cons, 'c1', (f'{C1_SPEARSTORM_COOLDOWN}秒', f'{C1_ENERGY}点元素能量', f'{C1_INTERVAL:g}秒'))
    _mentions(cons, 'c2', (f'{C2_WINDOW}秒内', '50%', f'{C2_SHRED}%', f'{C2_SHRED_DURATION}秒'))
    _mentions(cons, 'c4', (f'{C4_ATTACK}%', f'{C4_A4_RATIO}%', f'{C4_A4_CAP}点'))
    _mentions(cons, 'c6', (f'{C6_ELEVATION}%', f'{C6_PARTY_ELEVATION}%'))
