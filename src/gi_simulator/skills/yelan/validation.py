"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_HP_BONUS,
                         A4_INITIAL, A4_PER_SECOND, A4_MAX, C2_INTERVAL, C4_HP_PER_MARK, C4_MAX_MARKS,
                         C4_DURATION, C6_MULTIPLIER, C6_ARROWS, C6_DURATION, THROW_HITS)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'yelan {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'yelan {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    _contains(record[part]['description'], part, phrases)


def _contains(text, part, phrases):
    missing = [p for p in phrases if p not in text]
    if missing:
        raise ValueError(f'yelan {part} no longer mentions {missing}')


def _pct(value):
    return f'{value:g}%'


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['yelan']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    _constant(skill['param2'], 'breakthrough chance', .34)
    _constant(skill['param4'], 'skill cooldown')
    _constant(burst['param3'], 'burst duration')
    _constant(burst['param4'], 'burst cooldown')
    _constant(burst['param5'], 'burst energy', ENERGY_MAX)
    validate_character_names('yelan', directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/yelan.json', directory)
    # 四段伤害为两支同倍率箭矢；玄掷玲珑为三支。
    _contains(' '.join(talents['combat1']['attributes']['labels']), 'combat1', ('{param4:F1P}+{param4:F1P}',))
    _contains(' '.join(talents['combat3']['attributes']['labels']), 'combat3', (f'*{THROW_HITS}',))
    _mentions(talents, 'passive1', ('/'.join(_pct(v) for v in A1_HP_BONUS),))
    _mentions(talents, 'passive2', (_pct(A4_INITIAL), _pct(A4_PER_SECOND), _pct(A4_MAX)))
    cons = read_json('ChineseSimplified/constellations/yelan.json', directory)
    _mentions(cons, 'c1', ('1次',))
    _mentions(cons, 'c2', ('14%', f'{C2_INTERVAL:g}秒'))
    _mentions(cons, 'c4', (_pct(C4_HP_PER_MARK), _pct(C4_HP_PER_MARK * C4_MAX_MARKS), f'{C4_DURATION}秒'))
    _mentions(cons, 'c6', (_pct(C6_MULTIPLIER * 100), f'{C6_DURATION}秒', f'{C6_ARROWS}枚'))
