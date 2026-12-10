"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, CHALICE_DURATION, A1_MASTERY,
                         A1_MASTERY_DURATION, A4_HP_THRESHOLD, A4_BONUS_PER_1000, A4_BONUS_MAX, C1_ILLUSION_BONUS,
                         C1_AURA_EXTENSION, C2_SHRED, C2_DURATION, C4_ENERGY, C4_BURST_BONUS, C4_DURATION,
                         C6_CRIT_RATE_PER_1000, C6_CRIT_DAMAGE_PER_1000, C6_CRIT_RATE_MAX, C6_CRIT_DAMAGE_MAX)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'nilou {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['nilou']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param4']) != {ENERGY_MAX}:
        raise ValueError('nilou burst energy changed upstream')
    validate_character_names('nilou', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/nilou.json', directory)
    _mentions(talents, 'combat2', ('第三段舞步将移除翩转状态', '退场时解除'))
    _mentions(talents, 'passive1', (f'{CHALICE_DURATION}秒', f'{A1_MASTERY}点', f'{A1_MASTERY_DURATION}秒', '丰穰之核无法触发超绽放与烈绽放'))
    _mentions(talents, 'passive2', (f'{A4_HP_THRESHOLD}', f'{A4_BONUS_PER_1000}%', f'{A4_BONUS_MAX}%'))
    cons = read_json('ChineseSimplified/constellations/nilou.json', directory)
    _mentions(cons, 'c1', (f'{C1_ILLUSION_BONUS}%', f'{C1_AURA_EXTENSION}秒'))
    _mentions(cons, 'c2', (f'{C2_SHRED}%', f'{C2_DURATION}秒'))
    _mentions(cons, 'c4', (f'{C4_ENERGY}点元素能量', f'{C4_BURST_BONUS}%', f'{C4_DURATION}秒'))
    _mentions(cons, 'c6', (f'{C6_CRIT_RATE_PER_1000}%', f'{C6_CRIT_DAMAGE_PER_1000}%', f'{C6_CRIT_RATE_MAX}%',
                           f'{C6_CRIT_DAMAGE_MAX}%'))
