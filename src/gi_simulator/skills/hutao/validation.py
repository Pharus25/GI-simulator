"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, ATTACK_CAP, LOW_HP,
                         A1_CRIT_RATE, A1_DURATION, A4_PYRO_BONUS, C2_HP)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'hutao {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['hutao']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param6']) != {ENERGY_MAX}:
        raise ValueError('hutao burst energy changed upstream')
    validate_character_names('hutao', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/hutao.json', directory)
    _mentions(talents, 'combat2', (f'基础攻击力的{ATTACK_CAP}%', '每4秒'))
    _mentions(talents, 'combat3', (f'低于或等于{LOW_HP}%',))
    _mentions(talents, 'passive1', (f'暴击率提高{A1_CRIT_RATE}%', f'持续{A1_DURATION}秒'))
    _mentions(talents, 'passive2', (f'低于或等于{LOW_HP}%', f'{A4_PYRO_BONUS}%火元素伤害加成'))
    cons = read_json('ChineseSimplified/constellations/hutao.json', directory)
    _mentions(cons, 'c2', (f'生命值上限的{C2_HP}%',))
