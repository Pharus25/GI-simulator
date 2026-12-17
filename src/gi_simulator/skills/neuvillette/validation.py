"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, LOW_HP, A1_DURATION,
                         A4_THRESHOLD, A4_PER_PERCENT, A4_CAP, C2_CRIT_DAMAGE, C4_INTERVAL, C6_EXTEND, C6_CURRENT_HP,
                         C6_INTERVAL, C6_CURRENTS)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'neuvillette {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['neuvillette']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param4']) != {ENERGY_MAX}:
        raise ValueError('neuvillette burst energy changed upstream')
    validate_character_names('neuvillette', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/neuvillette.json', directory)
    _mentions(talents, 'combat1', (f'若生命值高于{LOW_HP}%', '持续3秒'))
    _mentions(talents, 'passive1', (f'持续{A1_DURATION}秒', '110%/125%/160%'))
    _mentions(talents, 'passive2', (f'生命值上限{A4_THRESHOLD}%', f'每1%使那维莱特获得{A4_PER_PERCENT}%', f'至多提升{A4_CAP}%'))
    cons = read_json('ChineseSimplified/constellations/neuvillette.json', directory)
    _mentions(cons, 'c1', ('获得一层',))
    _mentions(cons, 'c2', (f'暴击伤害提升{C2_CRIT_DAMAGE}%',))
    _mentions(cons, 'c4', ('受到治疗时', '产生1枚源水之滴', f'每{C4_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c6', (f'持续时间延长{C6_EXTEND}秒', f'每{C6_INTERVAL}秒', '额外释放两道洪流',
                           f'生命值上限{C6_CURRENT_HP}%', '视为重击·衡平推裁造成的伤害'))
    if C6_CURRENTS != 2:
        raise ValueError('neuvillette C6 current count changed')
