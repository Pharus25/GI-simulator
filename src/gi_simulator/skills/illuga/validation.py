"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MAX_CONSTRUCT_STACKS,
                         A1_DURATION, A1_CRIT_RATE, A1_CRIT_DAMAGE, A1_MASTERY, A4_GEO_RATIOS, A4_LUNAR_RATIOS,
                         C1_ENERGY, C1_INTERVAL, C2_STACKS, C2_MASTERY_RATIO, C2_DEFENSE_RATIO, C4_DEFENSE,
                         C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_MASTERY, OATH_NAME, STACK_NAME, BURST_NAME)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'illuga {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'illuga {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'illuga {part} description no longer mentions {missing}')


def _ratios(values):
    return '/'.join(f'{v}%' for v in values)


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['illuga']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('skill cooldown', skill['param5'], 15),
                                 ('song stacks', burst['param5'], 21),
                                 ('construct stacks', burst['param6'], 5),
                                 ('song duration', burst['param7'], 20),
                                 ('burst cooldown', burst['param8'], 15),
                                 ('burst energy', burst['param9'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('illuga', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/illuga.json', directory)
    _mentions(talents, 'combat2', ('岩元素伤害',))
    _mentions(talents, 'combat3', ('当前场上角色', '普通攻击、重击、下落攻击、元素战技或元素爆发', '消耗1层',
                                   '基于叶洛亚的元素精通', '月结晶反应造成的伤害', '岩元素创造物',
                                   f'至多通过这种方式额外获得{MAX_CONSTRUCT_STACKS}层', '层数耗尽时'))
    _mentions(talents, 'passive1', (f'持续{A1_DURATION}秒', OATH_NAME, f'暴击率提升{A1_CRIT_RATE}%',
                                    f'暴击伤害提升{A1_CRIT_DAMAGE}%', '月兆·满辉', f'元素精通提升{A1_MASTERY}点',
                                    '其他角色'))
    _mentions(talents, 'passive2', (STACK_NAME, '水元素或岩元素角色', _ratios(A4_GEO_RATIOS),
                                    _ratios(A4_LUNAR_RATIOS)))
    _mentions(talents, 'passive3', ('月兆将会上升一级',))
    cons = read_json('ChineseSimplified/constellations/illuga.json', directory)
    _mentions(cons, 'c1', ('岩元素相关反应', f'{C1_ENERGY}点元素能量', f'每{C1_INTERVAL}秒'))
    _mentions(cons, 'c2', (f'每消耗{C2_STACKS}层', f'元素精通的{C2_MASTERY_RATIO}%', f'防御力的{C2_DEFENSE_RATIO}%',
                           '视为元素爆发伤害'))
    _mentions(cons, 'c4', (BURST_NAME, '当前场上角色', f'防御力提升{C4_DEFENSE}点'))
    _mentions(cons, 'c6', (f'暴击率提升{C6_CRIT_RATE}%', f'暴击伤害提升{C6_CRIT_DAMAGE}%',
                           f'元素精通提升{C6_MASTERY}点'))
