"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_COOLDOWN,
                         SKILL_MAX_HOLD, BURST_COOLDOWN, A1_CHANCE, A1_HEAL_RATIO, A4_ENERGY_RATIO, C1_HOLD_SECONDS,
                         C1_DAMAGE_BONUS, C2_ATTACK_SPEED, C2_DURATION, C4_SHRED, C6_REDUCTION, C6_HITS, C6_DURATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'jean {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'jean {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'jean {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['jean']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param3'], 'skill max hold', SKILL_MAX_HOLD)
    _constant(values['combat2']['param4'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param7'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param8'], 'burst energy', ENERGY_MAX)
    validate_character_names('jean', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/jean.json', directory)
    _mentions(talents, 'combat3', ('所有角色', '持续恢复生命值', '出入领域的敌人'))
    _mentions(talents, 'passive1', (f'{A1_CHANCE * 100:g}%', '所有角色', f'攻击力{A1_HEAL_RATIO}%'))
    _mentions(talents, 'passive2', (f'{A4_ENERGY_RATIO * 100:g}%元素能量',))
    cons = read_json('ChineseSimplified/constellations/jean.json', directory)
    _mentions(cons, 'c1', (f'超过{C1_HOLD_SECONDS}秒', f'{C1_DAMAGE_BONUS}%'))
    _mentions(cons, 'c2', (f'{C2_ATTACK_SPEED}%攻击速度', f'{C2_DURATION}秒'))
    _mentions(cons, 'c4', ('风元素抗性', f'{C4_SHRED}%'))
    _mentions(cons, 'c6', (f'{C6_REDUCTION}%', f'{C6_HITS}次攻击', f'{C6_DURATION}秒'))
