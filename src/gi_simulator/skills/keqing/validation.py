"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_COOLDOWN,
                         BURST_COOLDOWN, A1_SECONDS, A4_CRIT_RATE, A4_ENERGY_RECHARGE, A4_DURATION, C1_MULTIPLIER,
                         C2_COOLDOWN, C4_ATTACK_PERCENT, C4_DURATION, C6_ELECTRO_BONUS, C6_DURATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'keqing {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'keqing {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'keqing {part} no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['keqing']
    validate_skill_arrays({f'{c}.{k}': v for c in ('combat1', 'combat2', 'combat3') for k, v in values[c].items()})
    _constant(values['combat2']['param4'], 'skill cooldown', SKILL_COOLDOWN)
    _constant(values['combat3']['param4'], 'burst cooldown', BURST_COOLDOWN)
    _constant(values['combat3']['param5'], 'burst energy', ENERGY_MAX)
    validate_character_names('keqing', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/keqing.json', directory)
    _mentions(talents, 'combat2', ('雷楔', '雷暴连斩'))
    _mentions(talents, 'combat3', ('连斩', '最后一击'))
    _mentions(talents, 'passive1', (f'{A1_SECONDS}秒内', '雷元素附魔'))
    _mentions(talents, 'passive2', (f'暴击率提升{A4_CRIT_RATE}%', f'元素充能效率提升{A4_ENERGY_RECHARGE}%',
                                    f'持续{A4_DURATION}秒'))
    cons = read_json('ChineseSimplified/constellations/keqing.json', directory)
    _mentions(cons, 'c1', (f'{C1_MULTIPLIER}%攻击力', '雷元素范围伤害'))
    _mentions(cons, 'c2', ('50%几率', '元素微粒', f'每{C2_COOLDOWN}秒'))
    _mentions(cons, 'c4', (f'{C4_DURATION}秒内', f'攻击力提升{C4_ATTACK_PERCENT}%'))
    _mentions(cons, 'c6', (f'{C6_ELECTRO_BONUS}%雷元素伤害加成', f'持续{C6_DURATION}秒', '分别独立存在'))
