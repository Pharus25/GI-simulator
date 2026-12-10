"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MAX_RESOLVE, EYE_INTERVAL,
                         A1_RESOLVE, A1_INTERVAL, A4_ENERGY_PER_ER, A4_ELECTRO_PER_ER, ISSHIN_RESTORE_MAX,
                         C2_DEFENSE_IGNORE, C4_ATTACK, C4_DURATION, C6_MAX, C6_INTERVAL)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'raidenshogun {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'raidenshogun {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'raidenshogun {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['raidenshogun']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('eye duration', skill['param3'], None), ('skill cooldown', skill['param5'], None),
                                 ('isshin duration', burst['param18'], None), ('burst cooldown', burst['param19'], None),
                                 ('burst energy', burst['param20'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('raidenshogun', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/raidenshogun.json', directory)
    _mentions(talents, 'combat2', (f'每{EYE_INTERVAL}秒至多进行一次协同攻击',))
    _mentions(talents, 'combat3', (f'至多积攒{MAX_RESOLVE}层愿力', f'在持续期间内至多触发{ISSHIN_RESTORE_MAX}次',
                                   '视为元素爆发伤害', '退场时解除'))
    _mentions(talents, 'passive1', (f'{A1_RESOLVE}层愿力', f'每{A1_INTERVAL}秒至多触发一次'))
    _mentions(talents, 'passive2', (f'{A4_ENERGY_PER_ER}%', f'{A4_ELECTRO_PER_ER}%'))
    cons = read_json('ChineseSimplified/constellations/raidenshogun.json', directory)
    _mentions(cons, 'c1', ('80%', '20%'))
    _mentions(cons, 'c2', (f'{C2_DEFENSE_IGNORE}%',))
    _mentions(cons, 'c4', (f'{C4_ATTACK}%', f'{C4_DURATION}秒'))
    _mentions(cons, 'c6', ('1秒', f'至多触发{C6_MAX}次'))
