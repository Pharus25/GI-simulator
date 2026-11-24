"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SKILL_NIGHTSOUL, MOMENTUM_MAX,
                         MOMENTUM_ICD, A1_NIGHTSOUL, A1_LIMIT, A4_MAX, A4_DURATION, A4_BONUS, C1_BONUS, C2_MOMENTUM,
                         C2_NIGHTSOUL, C2_WINDOW, C4_ENERGY, C4_BONUS)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'mualani {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['mualani']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param3']) != {ENERGY_MAX}:
        raise ValueError('mualani burst energy changed upstream')
    if set(values['combat2']['param5']) != {SKILL_NIGHTSOUL}:
        raise ValueError('mualani nightsoul maximum changed upstream')
    validate_character_names('mualani', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/mualani.json', directory)
    _mentions(talents, 'combat2', (f'获得{SKILL_NIGHTSOUL}点夜魂值', f'至多叠加{MOMENTUM_MAX}层', f'每{MOMENTUM_ICD}秒',
                                   '被视为普通攻击伤害', f'拥有{MOMENTUM_MAX}层浪势充能时'))
    _mentions(talents, 'passive1', (f'恢复{A1_NIGHTSOUL}点夜魂值', f'至多通过这种方式产生{A1_LIMIT}个豚豚球'))
    _mentions(talents, 'passive2', (f'持续{A4_DURATION}秒', f'至多叠加{A4_MAX}层',
                                    f'{A4_BONUS}%/{A4_BONUS * 2}%/{A4_BONUS * 3}%'))
    cons = read_json('ChineseSimplified/constellations/mualani.json', directory)
    _mentions(cons, 'c1', ('第一次巨浪鲨鲨撕咬', f'生命值上限的{C1_BONUS}%'))
    _mentions(cons, 'c2', (f'获得{C2_MOMENTUM}层', '获得1层浪势充能', f'{C2_WINDOW}秒内，额外恢复{C2_NIGHTSOUL}点夜魂值'))
    _mentions(cons, 'c4', (f'恢复{C4_ENERGY}点元素能量', f'伤害提升{C4_BONUS}%'))
    _mentions(cons, 'c6', ('移除原本每次夜魂加持只能触发一次的限制',))
