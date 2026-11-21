"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, MAX_DEW, A1_DURATION,
                         A1_FIXED_CRIT_RATE, A1_FIXED_CRIT_DAMAGE, A1_GLEAM_CRIT_RATE, A1_GLEAM_CRIT_DAMAGE,
                         A4_SKILL_BONUS_PER_EM, A4_SKILL_BONUS_MAX, LUNAR_BASE_PER_EM, LUNAR_BASE_MAX, C1_DURATION,
                         C1_HEAL_MASTERY, C1_INTERVAL, C2_BLOOM_MASTERY, C2_LUNAR_MASTERY, C2_GLEAM_BONUS, C4_ENERGY,
                         C4_INTERVAL, C6_HYMNS, C6_MAX_STRIKES, C6_GLEAM_ELEVATION)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'lauma {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'lauma {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'lauma {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['lauma']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('sanctuary duration', skill['param6'], None), ('moon song duration', skill['param7'], None),
                                 ('shred duration', skill['param9'], None), ('skill cooldown', skill['param10'], None),
                                 ('burst hymns', burst['param1'], 18), ('hymns per song', burst['param2'], 6),
                                 ('hymn duration', burst['param5'], None), ('burst cooldown', burst['param6'], None),
                                 ('burst energy', burst['param7'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('lauma', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/lauma.json', directory)
    _mentions(talents, 'combat2', ('消耗所有草露', f'至多通过这种方式消耗{MAX_DEW}枚草露', '草元素抗性与水元素抗性降低'))
    _mentions(talents, 'combat3', ('至多触发一次', '每层「苍色祷歌」独立计算持续时间'))
    _mentions(talents, 'passive1', (f'{A1_DURATION}秒', f'暴击率固定为{A1_FIXED_CRIT_RATE}%',
                                    f'暴击伤害固定为{A1_FIXED_CRIT_DAMAGE}%', f'暴击率提升{A1_GLEAM_CRIT_RATE}%',
                                    f'暴击伤害提升{A1_GLEAM_CRIT_DAMAGE}%'))
    _mentions(talents, 'passive2', (f'{A4_SKILL_BONUS_PER_EM:g}%', f'{A4_SKILL_BONUS_MAX}%'))
    _mentions(talents, 'passive3', ('转为触发月绽放', f'{LUNAR_BASE_PER_EM:g}%', f'{LUNAR_BASE_MAX}%', '月兆将会上升一级'))
    cons = read_json('ChineseSimplified/constellations/lauma.json', directory)
    _mentions(cons, 'c1', (f'{C1_DURATION}秒', f'元素精通的{C1_HEAL_MASTERY}%', f'{C1_INTERVAL}秒'))
    _mentions(cons, 'c2', (f'元素精通的{C2_BLOOM_MASTERY}%', f'元素精通的{C2_LUNAR_MASTERY}%', f'提升{C2_GLEAM_BONUS}%'))
    _mentions(cons, 'c4', (f'{C4_ENERGY}点元素能量', f'{C4_INTERVAL}秒'))
    _mentions(cons, 'c6', ('元素精通的185%', f'{C6_HYMNS}层', f'至多触发{C6_MAX_STRIKES}次', '元素精通150%',
                           f'{C6_GLEAM_ELEVATION}%'))
