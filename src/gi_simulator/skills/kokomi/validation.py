"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, PASSIVE_HEALING_BONUS,
                         A4_HEALING_BONUS_RATIO, C1_RATIO, C2_THRESHOLD, C2_JELLYFISH_BONUS, C2_GARMENT_BONUS,
                         C4_ENERGY, C4_ICD, C6_THRESHOLD, C6_HYDRO_BONUS, C6_DURATION)

KEY = 'sangonomiyakokomi'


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
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    # 化海月存在时间、冷却与爆发持续时间、冷却、能量在各等级一致，按帧数据处理。
    _constant(skill['param4'], 'jellyfish duration', 12)
    _constant(skill['param5'], 'skill cooldown')
    _constant(burst['param6'], 'burst duration')
    _constant(burst['param7'], 'burst cooldown')
    _constant(burst['param8'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    labels = talents['combat3']['attributes']['labels']
    for label in ('技能伤害|{param1:F1P}生命值上限', '普通攻击伤害提升|{param4:F1P}生命值上限',
                  '重击伤害提升|{param5:F1P}生命值上限', '化海月伤害提升|{param9:F1P}生命值上限'):
        if label not in labels:
            raise ValueError(f'{KEY} combat3 label changed: {label}')
    _mentions(talents, 'passive1', ('重置化海月的存在时间',))
    _mentions(talents, 'passive2', (f'{A4_HEALING_BONUS_RATIO}%',))
    _mentions(talents, 'passive4', (f'{PASSIVE_HEALING_BONUS}%', '暴击率降低100%'))
    constellations = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(constellations, 'c1', (f'{C1_RATIO}%', '不被视为普通攻击伤害'))
    _mentions(constellations, 'c2', (f'{C2_THRESHOLD}%', f'{C2_JELLYFISH_BONUS}%', f'{C2_GARMENT_BONUS}%'))
    _mentions(constellations, 'c4', (f'{C4_ENERGY}点', f'{C4_ICD}秒'))
    _mentions(constellations, 'c6', (f'{C6_THRESHOLD}%', f'{C6_HYDRO_BONUS}%', f'{C6_DURATION}秒'))
