"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, BENISON_HITS, BENISON_LIMIT,
                         A1_STACKS, A1_INTERVAL, A4_PER_1000_HP, A4_MAX_SPEED, C1_ENERGY, C2_SHIELD_STRENGTH,
                         C2_DURATION, C4_EXTRA_DURATION, C6_SPEED)

KEY = 'dahlia'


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


def _number(value):
    return f'{value:g}'


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    # 战技冷却 9 秒（帧数据 540 帧）；西风之眷 12 秒、能量 60、冷却 15 秒（帧数据 900 帧）。
    _constant(skill['param2'], 'skill cooldown', 9)
    _constant(burst['param4'], 'favor duration', 12)
    _constant(burst['param5'], 'burst energy', ENERGY_MAX)
    _constant(burst['param6'], 'burst cooldown', 15)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    _mentions(talents, 'combat3', ('水元素伤害有250%的吸收效果', '生命值上限', '因伤害破碎时',
                                   f'普通攻击每命中敌人{BENISON_HITS}次', f'至多获得{BENISON_LIMIT}层祝颂效果',
                                   '队伍中自己的当前场上角色'))
    _mentions(talents, 'passive1', ('冻结反应', f'{A1_STACKS}层「祝颂」', f'{A1_INTERVAL}秒内至多触发一次'))
    _mentions(talents, 'passive2', ('当前场上角色', '每1000点生命值上限', f'{_number(A4_PER_1000_HP)}%攻击速度',
                                    f'至多通过这种方式提升至{A4_MAX_SPEED}%攻击速度'))
    constellations = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(constellations, 'c1', ('每获得一层', f'恢复{_number(C1_ENERGY)}点元素能量'))
    _mentions(constellations, 'c2', ('消耗', '处于圣眷护盾庇护下的角色', f'护盾强效提升{C2_SHIELD_STRENGTH}%',
                                     f'持续{C2_DURATION}秒'))
    _mentions(constellations, 'c4', (f'延长{C4_EXTRA_DURATION}秒',))
    _mentions(constellations, 'c6', ('当前场上角色', f'攻击速度提升{C6_SPEED}%'))
