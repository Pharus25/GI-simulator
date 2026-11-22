"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, SPIRIT_MAX, SPIRIT_PER_NORMAL,
                         BURST_NIGHTSOUL, A1_ATTACK, A1_DURATION, A4_PER_SPIRIT, A4_CAP, A4_DURATION)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'mavuika {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['mavuika']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param9']) != {SPIRIT_MAX}:
        raise ValueError('mavuika Fighting Spirit maximum changed upstream')
    validate_character_names('mavuika', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/mavuika.json', directory)
    _mentions(talents, 'combat3', ('至少50%战意', f'获得{SPIRIT_PER_NORMAL}点战意', '每0.1秒', f'获得{BURST_NIGHTSOUL}点夜魂值'))
    _mentions(talents, 'passive1', (f'攻击力提升{A1_ATTACK}%', f'持续{A1_DURATION}秒'))
    _mentions(talents, 'passive2', (f'{A4_PER_SPIRIT}%', f'至多使队伍中的当前场上角色造成的伤害提升{A4_CAP}%',
                                    f'持续{A4_DURATION}秒'))
