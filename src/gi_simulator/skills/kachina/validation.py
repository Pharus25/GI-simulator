"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (
    A1_DURATION, A1_GEO_BONUS, A4_DEF_RATIO, C1_ENERGY, C1_ENERGY_COOLDOWN,
    C2_NIGHTSOUL, C4_DEFENSE_SINGLE, C6_COOLDOWN, C6_MULTIPLIER, CONSTELLATION_NAMES,
    DEFINITION, ENERGY_MAX, NIGHTSOUL_INITIAL, TALENT_NAMES, TERMS,
)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'kachina {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'kachina {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'kachina {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['kachina']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({
        **{f'combat2.{k}': v for k, v in skill.items()},
        **{f'combat3.{k}': v for k, v in burst.items()},
    })
    for name, data, expected in (
        ('nightsoul max', skill['param3'], NIGHTSOUL_INITIAL),
        ('skill cooldown', skill['param4'], 20),
        ('burst duration', burst['param2'], 12),
        ('burst cooldown', burst['param3'], 18),
        ('burst energy', burst['param4'], ENERGY_MAX),
    ):
        _constant(data, name, expected)
    validate_character_names('kachina', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/kachina.json', directory)
    _mentions(talents, 'combat2', ('60点夜魂值', '夜魂加持', '冲天转转', '具有夜魂性质'))
    _mentions(talents, 'combat3', ('超级钻钻领域',))
    _mentions(talents, 'passive1', ('夜魂迸发', f'{A1_GEO_BONUS}%', f'{int(A1_DURATION)}秒'))
    _mentions(talents, 'passive2', ('冲天转转', f'{A4_DEF_RATIO}%'))
    cons = read_json('ChineseSimplified/constellations/kachina.json', directory)
    _mentions(cons, 'c1', ('冲天转转', f'{C1_ENERGY}点元素能量', f'{int(C1_ENERGY_COOLDOWN)}秒'))
    _mentions(cons, 'c2', (f'{int(C2_NIGHTSOUL)}点夜魂值', '冲天转转'))
    _mentions(cons, 'c4', ('超级钻钻领域', f'{C4_DEFENSE_SINGLE}%'))
    _mentions(cons, 'c6', (f'{C6_MULTIPLIER}%', f'{int(C6_COOLDOWN)}秒'))
