"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MODE_DURATION,
                         SKILL_COOLDOWN, FOUR_WINDS_COOLDOWN, AZURE_DEVOUR_HITS, A1_BONUS_PER_1000_ATK, A1_MAX_BONUS,
                         A1_MULTIPLIERS, A4_BONUS_PER_STACK, A4_DURATION, A4_MAX_STACKS, A4_MEMBER_INTERVAL,
                         C1_MULTIPLIER, C4_BONUS, C4_DURATION, C6_CRIT_DAMAGE_PER_STACK)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'varka {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'varka {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases, field='description'):
    text = record[part]['description'] if field == 'description' else '\n'.join(record[part]['attributes']['labels'])
    missing = [p for p in phrases if p not in text]
    if missing:
        raise ValueError(f'varka {part} no longer mentions {missing}')


def _percent(value):
    return f'{value * 100:g}%'


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['varka']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param2'], 'mode duration', MODE_DURATION)
    _constant(values['combat2']['param18'], 'Four Winds cooldown', FOUR_WINDS_COOLDOWN)
    _constant(values['combat2']['param19'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param3'], 'burst cooldown')
    _constant(values['combat3']['param4'], 'burst energy', ENERGY_MAX)
    validate_character_names('varka', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/varka.json', directory)
    # 分量的命中顺序依赖标签中的参数排列。
    _mentions(talents, 'combat1', ('{param3:F1P}+{param2:F1P}', '{param5:F1P}+{param4:F1P}',
                                   '{param6:F1P}+{param7:F1P}', '{param8:F1P}+{param9:F1P}'), field='labels')
    _mentions(talents, 'combat2', ('{param5:F1P}+{param4:F1P}', '{param7:F1P}+{param6:F1P}',
                                   '{param8:F1P}+{param9:F1P}', '{param14:F1P}+{param15:F1P}',
                                   f'{{param16:F1P}}*{AZURE_DEVOUR_HITS}+{{param17:F1P}}*{AZURE_DEVOUR_HITS}'),
              field='labels')
    _mentions(talents, 'combat2', ('火元素、水元素、雷元素或冰元素', '无法进行下落攻击', '不消耗体力'))
    _mentions(talents, 'combat3', ('优先级',))
    _mentions(talents, 'passive1', (f'1000点', f'{A1_BONUS_PER_1000_ATK}%', f'{A1_MAX_BONUS}%',
                                    *(_percent(m) for m in A1_MULTIPLIERS[1:])))
    _mentions(talents, 'passive2', (f'{A4_BONUS_PER_STACK}%', f'{A4_DURATION}秒', f'{A4_MAX_STACKS}层',
                                    f'{A4_MEMBER_INTERVAL}秒'))
    cons = read_json('ChineseSimplified/constellations/varka.json', directory)
    _mentions(cons, 'c1', ('额外获得一次', _percent(C1_MULTIPLIER)))
    _mentions(cons, 'c2', ('800%',))
    _mentions(cons, 'c4', (f'{C4_BONUS}%', f'{C4_DURATION}秒'))
    _mentions(cons, 'c6', ('不消耗四风将起的可用次数', f'{C6_CRIT_DAMAGE_PER_STACK}%'))
