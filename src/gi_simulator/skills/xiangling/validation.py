"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A4_ATTACK_BONUS,
                         A4_DURATION, C1_SHRED, C1_DURATION, C2_DELAY, C4_EXTENSION, C6_PYRO_BONUS)

KEY = 'xiangling'


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'{KEY} {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'{KEY} {name} changed upstream: {values[0]!r} (expected {expected!r})')
    return values[0]


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'{KEY} {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    _constant(skill['param2'], 'skill cooldown')
    _constant(burst['param5'], 'burst duration', 10)
    _constant(burst['param6'], 'burst cooldown')
    _constant(burst['param7'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    labels = talents['combat1']['attributes']['labels']
    if '三段伤害|{param3:F1P}+{param3:F1P}' not in labels or '四段伤害|{param4:F1P}*4' not in labels:
        raise ValueError(f'{KEY} combat1 hit counts changed; review normal attacks')
    _mentions(talents, 'passive2', (f'{A4_ATTACK_BONUS}%', f'{A4_DURATION}秒'))
    constellations = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(constellations, 'c1', (f'{C1_SHRED}%', f'{C1_DURATION}秒'))
    _mentions(constellations, 'c2', (f'{C2_DELAY}秒', '75%'))
    _mentions(constellations, 'c4', (f'{C4_EXTENSION}%',))
    _mentions(constellations, 'c6', (f'{C6_PYRO_BONUS}%',))
