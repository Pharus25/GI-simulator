"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, OZ_FRAMES, A4_RATIO,
                         C1_RATIO, C2_BONUS, C4_RATIO, C4_HEAL, C6_RATIO, C6_EXTRA_DURATION)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'fischl {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['fischl']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param6']) != {ENERGY_MAX}:
        raise ValueError('fischl burst energy changed upstream')
    if set(values['combat2']['param4']) != {OZ_FRAMES / 60}:
        raise ValueError('fischl Oz duration changed upstream')
    validate_character_names('fischl', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/fischl.json', directory)
    _mentions(talents, 'passive2', ('当前场上自己的角色', '雷元素相关反应', f'菲谢尔{A4_RATIO}%攻击力'))
    cons = read_json('ChineseSimplified/constellations/fischl.json', directory)
    _mentions(cons, 'c1', ('奥兹不在战场上时', f'{C1_RATIO}%攻击力'))
    _mentions(cons, 'c2', (f'{C2_BONUS}%攻击力',))
    _mentions(cons, 'c4', (f'{C4_RATIO}%攻击力', f'恢复{C4_HEAL}%生命值'))
    _mentions(cons, 'c6', (f'延长{C6_EXTRA_DURATION}秒', f'菲谢尔{C6_RATIO}%攻击力'))
