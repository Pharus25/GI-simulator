"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MIDARE_WINDOW,
                         A4_BONUS_PER_EM, A4_DURATION, C1_COOLDOWN_REDUCTION, C2_MASTERY, C4_ENERGY_THRESHOLD,
                         C4_PRESS_ENERGY, C4_HOLD_ENERGY, C6_DURATION, C6_BONUS_PER_EM)

KEY = 'kaedeharakazuha'


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'kazuha {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'kazuha {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _contains(text, part, phrases):
    missing = [p for p in phrases if p not in text]
    if missing:
        raise ValueError(f'kazuha {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('press cooldown', skill['param2'], None), ('hold cooldown', skill['param4'], None),
                                 ('field duration', burst['param4'], None), ('burst cooldown', burst['param5'], None),
                                 ('burst energy', burst['param6'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    _contains(' '.join(talents['combat1']['attributes']['labels']), 'combat1', ('{param6:F1P}*3',))
    _contains(talents['combat2']['description'], 'combat2', (f'{MIDARE_WINDOW}秒',))
    _contains(talents['combat3']['description'], 'combat3', ('仅会发生一次',))
    _contains(talents['passive1']['description'], 'passive1', ('200%攻击力', '下落攻击伤害'))
    _contains(talents['passive2']['description'], 'passive2', (f'{A4_BONUS_PER_EM:g}%', f'{A4_DURATION}秒', '星扩散'))
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _contains(cons['c1']['description'], 'c1', (f'{C1_COOLDOWN_REDUCTION}%', '重置'))
    _contains(cons['c2']['description'], 'c2', (f'{C2_MASTERY}点', '无法叠加'))
    _contains(cons['c4']['description'], 'c4', (f'{C4_ENERGY_THRESHOLD}点', f'{C4_PRESS_ENERGY}、{C4_HOLD_ENERGY}点'))
    _contains(cons['c6']['description'], 'c6', (f'{C6_DURATION}秒', f'{C6_BONUS_PER_EM:g}%'))
