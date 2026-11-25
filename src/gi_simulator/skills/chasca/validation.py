"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_NIGHTSOUL, MAGAZINE,
                         A1_BONUS, A1_MAX_STACKS, A4_RATIO, C2_MULTIPLIER, C4_MULTIPLIER, C4_ENERGY, C6_DURATION,
                         C6_CRIT_DAMAGE)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'chasca {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['chasca']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param5']) != {ENERGY_MAX}:
        raise ValueError('chasca burst energy changed upstream')
    if set(values['combat2']['param5']) != {SKILL_NIGHTSOUL}:
        raise ValueError('chasca nightsoul maximum changed upstream')
    validate_character_names('chasca', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/chasca.json', directory)
    labels = talents['combat1']['attributes']['labels']
    if '三段伤害|{param3:F1P}*2' not in labels or '四段伤害|{param4:F1P}*3' not in labels:
        raise ValueError('chasca normal attack hit counts changed upstream')
    _mentions(talents, 'combat2', (f'获得{SKILL_NIGHTSOUL}点夜魂值', f'至多{MAGAZINE}枚', '第四枚、第五枚与第六枚',
                                   '该伤害视为普通攻击造成的伤害', '该伤害视为重击造成的伤害', '后装填入弹匣的「追影弹」会优先发射'))
    _mentions(talents, 'combat3', ('六枚「索魂弹」', '两枚索魂弹'))
    bonuses = '/'.join(f'{b}%' for b in A1_BONUS[1:])
    _mentions(talents, 'passive1', ('第三枚装入弹匣', '33.3%/66.7%/100%', bonuses, f'至多叠加{A1_MAX_STACKS}层'))
    _mentions(talents, 'passive2', (f'追影弹的{A4_RATIO}%', f'焕光追影弹的{A4_RATIO}%', '视为重击伤害'))
    cons = read_json('ChineseSimplified/constellations/chasca.json', directory)
    _mentions(cons, 'c1', ('第二枚装入弹匣', '提升33.3%'))
    _mentions(cons, 'c2', ('获得一层', f'攻击力{C2_MULTIPLIER}%', '至多触发一次'))
    _mentions(cons, 'c4', (f'恢复{C4_ENERGY}点元素能量', f'攻击力{C4_MULTIPLIER}%'))
    _mentions(cons, 'c6', (f'{C6_DURATION}秒内', '立即完成蓄力', f'暴击伤害提升{C6_CRIT_DAMAGE}%', f'每{C6_DURATION}秒至多获得一次'))
