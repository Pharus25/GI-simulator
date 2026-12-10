"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, NIGHTSOUL_MAX, A1_BURST_GAIN,
                         A1_HIT_GAIN, A1_HIT_INTERVAL, A1_HIT_LIMIT, A1_WINDOW, HYPERSENSE_COST, HYPERSENSE_INTERVAL,
                         HYPERSENSE_MULTIPLIER, BLESSING_DURATION, SEAL_DURATION, SEAL_ENERGY, SEAL_INTERVAL, SEAL_LIMIT,
                         C1_DURATION, C1_BONUS, C2_DURATION, C2_BONUS, C2_MAX, C4_SPEED, C4_ENERGY, C6_ATTACK,
                         C6_DURATION, C6_MAX_STACKS, C6_HYPERSENSE_RATIO)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'ororon {part} description no longer mentions {missing}')


def _number(value):
    return f'{value:g}'


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['ororon']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param5']) != {ENERGY_MAX}:
        raise ValueError('ororon burst energy changed upstream')
    validate_character_names('ororon', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/ororon.json', directory)
    _mentions(talents, 'passive1', (f'获得{A1_BURST_GAIN}点夜魂值', f'{A1_WINDOW}秒内', '水元素或雷元素',
                                    f'获得{A1_HIT_GAIN}点夜魂值', f'每{_number(A1_HIT_INTERVAL)}秒至多触发一次',
                                    f'至多触发{A1_HIT_LIMIT}次', f'上限为{NIGHTSOUL_MAX}点', '感电或月感电',
                                    f'至少{HYPERSENSE_COST}点夜魂值', f'攻击力的{HYPERSENSE_MULTIPLIER}%',
                                    f'每{_number(HYPERSENSE_INTERVAL)}秒至多触发一次',
                                    f'持续至多{BLESSING_DURATION}秒'))
    _mentions(talents, 'passive2', (f'持续{SEAL_DURATION}秒', '普攻、重击或下落攻击', f'恢复{SEAL_ENERGY}点元素能量',
                                    f'每{SEAL_INTERVAL}秒至多触发一次', f'至多触发{SEAL_LIMIT}次'))
    cons = read_json('ChineseSimplified/constellations/ororon.json', directory)
    _mentions(cons, 'c1', ('额外弹跳2次', f'持续{C1_DURATION}秒', f'伤害提升{C1_BONUS}%'))
    _mentions(cons, 'c2', (f'持续{C2_DURATION}秒', f'获得{C2_BONUS}%雷元素伤害加成', f'至多通过这种方式获得{C2_MAX}%'))
    _mentions(cons, 'c4', (f'旋转速度提升{C4_SPEED}%', f'恢复{C4_ENERGY}点元素能量'))
    _mentions(cons, 'c6', (f'攻击力提升{C6_ATTACK}%', f'持续{C6_DURATION}秒', f'至多叠加{C6_MAX_STACKS}层',
                           f'原本{C6_HYPERSENSE_RATIO}%的伤害'))
