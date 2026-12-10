"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_RATIO, A1_CAP,
                         A4_THRESHOLD, A4_BONUS_PER_EM, A4_BONUS_MAX, A4_CRIT_PER_EM, A4_CRIT_MAX, C2_FIXED_CRIT_RATE,
                         C2_FIXED_CRIT_DAMAGE, C2_DEFENSE_SHRED, C2_SHRED_DURATION, C2_LUNAR_CRIT_RATE,
                         C2_LUNAR_CRIT_DAMAGE, C4_MASTERY, C6_MASTERY_RATIO, C6_DURATION, C6_MAX, C6_INTERVAL)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'nahida {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['nahida']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param9']) != {ENERGY_MAX}:
        raise ValueError('nahida burst energy changed upstream')
    validate_character_names('nahida', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/nahida.json', directory)
    _mentions(talents, 'passive1', (f'{A1_RATIO}%', f'{A1_CAP}点'))
    _mentions(talents, 'passive2', (f'{A4_THRESHOLD}点', f'{A4_BONUS_PER_EM}%', f'{A4_CRIT_PER_EM}%', f'{A4_BONUS_MAX}%',
                                    f'{A4_CRIT_MAX}%'))
    cons = read_json('ChineseSimplified/constellations/nahida.json', directory)
    _mentions(cons, 'c2', (f'暴击率固定为{C2_FIXED_CRIT_RATE}%', f'暴击伤害固定为{C2_FIXED_CRIT_DAMAGE}%',
                           f'{C2_SHRED_DURATION}秒内，防御力降低{C2_DEFENSE_SHRED}%', f'暴击率提升{C2_LUNAR_CRIT_RATE}%',
                           f'暴击伤害提升{C2_LUNAR_CRIT_DAMAGE}%'))
    _mentions(cons, 'c4', (f'{C4_MASTERY}/120/140/160点',))
    _mentions(cons, 'c6', ('攻击力的200%', f'元素精通的{C6_MASTERY_RATIO}%', f'{C6_INTERVAL}秒', f'{C6_DURATION}秒',
                           f'{C6_MAX}次'))
