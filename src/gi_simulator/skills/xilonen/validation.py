"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_NIGHTSOUL, A1_NIGHTSOUL,
                         A1_BONUS, A4_DEFENSE, A4_DURATION, A4_INTERVAL, C1_CONSUMPTION, C1_TIME_LIMIT, C4_DEFENSE,
                         C4_STACKS, C4_DURATION, C6_DEFENSE, C6_DURATION, C6_INTERVAL, C6_HEAL_DEFENSE, C6_HEAL_INTERVAL)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'xilonen {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['xilonen']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param7']) != {ENERGY_MAX}:
        raise ValueError('xilonen burst energy changed upstream')
    if set(values['combat2']['param5']) != {90}:
        raise ValueError('xilonen nightsoul maximum changed upstream')
    validate_character_names('xilonen', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/xilonen.json', directory)
    _mentions(talents, 'combat2', (f'{SKILL_NIGHTSOUL}点夜魂值', '持续15秒', '三枚采样器'))
    _mentions(talents, 'passive1', (f'{A1_NIGHTSOUL}点夜魂值', '每0.1秒', f'提升{A1_BONUS}%'))
    _mentions(talents, 'passive2', (f'每{A4_INTERVAL}秒', f'防御力提升{A4_DEFENSE}%', f'持续{A4_DURATION}秒'))
    cons = read_json('ChineseSimplified/constellations/xilonen.json', directory)
    _mentions(cons, 'c1', (f'降低{C1_CONSUMPTION}%', f'延长{C1_TIME_LIMIT}%'))
    _mentions(cons, 'c2', ('造成的伤害提升50%', '攻击力提升45%', '生命值上限提升45%', '暴击伤害提升60%'))
    _mentions(cons, 'c4', (f'持续{C4_DURATION}秒', f'防御力的{C4_DEFENSE}%', f'生效{C4_STACKS}次', '普通攻击、重击与下落攻击'))
    _mentions(cons, 'c6', (f'持续{C6_DURATION}秒', f'防御力的{C6_DEFENSE}%', f'每{C6_HEAL_INTERVAL}秒',
                           f'防御力的{C6_HEAL_DEFENSE}%', f'每{C6_INTERVAL}秒至多', '冲刺、腾跃、普通攻击、下落攻击'))
