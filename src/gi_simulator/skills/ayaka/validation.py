"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, INFUSION_DURATION,
                         A1_DAMAGE_BONUS, A1_DURATION, A4_CRYO_BONUS, A4_DURATION, C1_COOLDOWN_REDUCTION, C1_ICD,
                         C2_DAMAGE_RATIO, C4_DEFENSE_SHRED, C4_DURATION, C6_CHARGED_BONUS, C6_INTERVAL,
                         C6_CLEAR_DELAY)

KEY = 'kamisatoayaka'


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'{KEY} {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'{KEY} {name} changed upstream: {values[0]!r} (expected {expected!r})')
    return values[0]


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'{KEY} {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    normal, skill, sprint, burst = values['combat1'], values['combat2'], values['combatsp'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    # 四段与重击各为三次相同倍率（标签 “*3”）；param5、param6 不再单独存在。
    if {'param5', 'param6'} & set(normal):
        raise ValueError(f'{KEY} normal attack 4 now has separate hit parameters; review components')
    _constant(sprint['param3'], 'senho infusion duration', INFUSION_DURATION)
    _constant(skill['param2'], 'skill cooldown')
    _constant(burst['param3'], 'burst duration')
    _constant(burst['param4'], 'burst cooldown')
    _constant(burst['param5'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    labels = talents['combat1']['attributes']['labels']
    if '四段伤害|{param4:F1P}*3' not in labels or '重击伤害|{param8:F1P}*3' not in labels:
        raise ValueError(f'{KEY} combat1 hit counts changed; review normal and charged attacks')
    _mentions(talents, 'passive1', (f'{A1_DURATION}秒', f'{A1_DAMAGE_BONUS}%'))
    _mentions(talents, 'passive2', (f'{A4_CRYO_BONUS}%', f'{A4_DURATION}秒'))
    constellations = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(constellations, 'c1', ('50%', f'{C1_COOLDOWN_REDUCTION}秒', f'{C1_ICD}秒'))
    _mentions(constellations, 'c2', ('两股', f'{C2_DAMAGE_RATIO}%'))
    _mentions(constellations, 'c4', (f'{C4_DEFENSE_SHRED}%', f'{C4_DURATION}秒'))
    _mentions(constellations, 'c6', (f'{C6_INTERVAL}秒', f'{C6_CHARGED_BONUS}%', f'{C6_CLEAR_DELAY}秒'))
