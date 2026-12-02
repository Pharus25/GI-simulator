"""固定上游数据的参数与名称校验，调用时才读取资源。"""
import math
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_CHARGES,
                         SKILL_COOLDOWN, MINE_DURATION, BURST_DURATION, BURST_COOLDOWN, A1_CHARGED_BONUS, A4_ENERGY,
                         C1_RATIO, C2_DEFENSE_SHRED, C2_DURATION, C4_MULTIPLIER, C6_ENERGY, C6_ENERGY_INTERVAL,
                         C6_PYRO_BONUS, C6_DURATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'klee {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'klee {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'klee {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['klee']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param5'], 'mine duration', MINE_DURATION)
    _constant(values['combat2']['param6'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param2'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param3'], 'burst energy', ENERGY_MAX)
    _constant(values['combat3']['param5'], 'burst duration', BURST_DURATION)
    for base, scaled in zip(values['combat3']['param1'], values['combat3']['param4']):
        if not math.isclose(scaled, base * C1_RATIO, rel_tol=1e-6):
            raise ValueError('klee combat3.param4 no longer matches 120% of burst damage')
    validate_character_names('klee', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/klee.json', directory)
    _mentions(talents, 'combat2', (f'初始拥有{SKILL_CHARGES}次可使用次数', '弹跳三次', '诡雷'))
    _mentions(talents, 'passive1', ('50%的几率', '爆裂火花', f'造成的伤害提升{A1_CHARGED_BONUS}%'))
    _mentions(talents, 'passive2', ('重击造成暴击后', f'恢复{A4_ENERGY}点元素能量'))
    cons = read_json('ChineseSimplified/constellations/klee.json', directory)
    _mentions(cons, 'c1', (f'{round(C1_RATIO * 100)}%的伤害',))
    _mentions(cons, 'c2', (f'防御力降低{C2_DEFENSE_SHRED}%', f'持续{C2_DURATION}秒'))
    _mentions(cons, 'c4', (f'{C4_MULTIPLIER}%攻击力', '火元素范围伤害'))
    _mentions(cons, 'c6', (f'每{C6_ENERGY_INTERVAL}秒', f'恢复{C6_ENERGY}点元素能量',
                           f'{C6_DURATION}秒内', f'{C6_PYRO_BONUS}%火元素伤害加成'))
