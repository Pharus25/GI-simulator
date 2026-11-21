"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MOONDEW_HITS,
                         GRAVITY_LB_HITS, A1_CRIT_RATE, A1_DURATION, A1_MAX_STACKS, LUNAR_BASE_PER_1000_HP,
                         LUNAR_BASE_MAX, C1_INTERVAL, C1_ENERGY, C1_SHIELD_HP, C1_SHIELD_DURATION, C2_GRAVITY_RATE,
                         C2_HP, C2_DURATION, C2_ATTACK_HP, C2_MASTERY_HP, C2_DEFENSE_HP, C4_ENERGY, C4_INTERVAL,
                         C6_CRIT_DAMAGE, C6_DURATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'columbina {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'columbina {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'columbina {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['columbina']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('gravity max', skill['param8'], 60), ('ripple duration', skill['param9'], None),
                                 ('skill cooldown', skill['param10'], None), ('domain duration', burst['param3'], None),
                                 ('burst cooldown', burst['param4'], None), ('burst energy', burst['param5'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('columbina', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/columbina.json', directory)
    labels = ' '.join(talents['combat1']['attributes']['labels'] + talents['combat2']['attributes']['labels'])
    if f'*{MOONDEW_HITS}' not in labels or f'*{GRAVITY_LB_HITS}' not in labels:
        raise ValueError('columbina hit counts changed upstream; review mechanics')
    _mentions(talents, 'combat1', ('消耗一枚草露', f'{MOONDEW_HITS}次草元素范围伤害'))
    _mentions(talents, 'passive1', (f'{A1_CRIT_RATE}%', f'{A1_DURATION}秒', f'至多叠加{A1_MAX_STACKS}层'))
    _mentions(talents, 'passive2', ('33%', '每18秒至多通过这种方式为队伍提供3枚山月草露'))
    _mentions(talents, 'passive3', ('月感电/月绽放/月结晶', f'{LUNAR_BASE_PER_1000_HP:g}%', f'{LUNAR_BASE_MAX}%',
                                    '月兆将会上升一级'))
    cons = read_json('ChineseSimplified/constellations/columbina.json', directory)
    _mentions(cons, 'c1', (f'{C1_INTERVAL}秒', f'{C1_ENERGY}点元素能量', f'{C1_SHIELD_HP}%', f'{C1_SHIELD_DURATION}秒', '1.5%'))
    _mentions(cons, 'c2', (f'{C2_GRAVITY_RATE}%', f'{C2_HP}%', f'{C2_DURATION}秒', f'{C2_ATTACK_HP}%',
                           f'{C2_MASTERY_HP:g}%', f'{C2_DEFENSE_HP}%', '7%'))
    _mentions(cons, 'c3', ('1.5%',))
    _mentions(cons, 'c4', (f'{C4_ENERGY}点元素能量', '12.5%/2.5%/12.5%', f'{C4_INTERVAL}秒', '1.5%'))
    _mentions(cons, 'c5', ('1.5%',))
    _mentions(cons, 'c6', (f'{C6_CRIT_DAMAGE}%', f'{C6_DURATION}秒', '7%'))
