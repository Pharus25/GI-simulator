"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, RECAST_WINDOW,
                         A1_HAMMER_ATTACK, A4_ATTACK_FLOOR, A4_MAX, A4_DURATION, C1_ENERGY, C1_INTERVAL, C2_BASE,
                         C2_STEP, C2_MAX, C4_RICOCHET_ATTACK, C6_DURATION, C6_ATTACK, C6_BUFF_DURATION, HAMMER_NAME,
                         RALLY_NAME, WITCH_HUNT_NAME, RECAST_NAME, BELL_NAME, HUNT_NAME)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'prune {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'prune {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'prune {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['prune']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('skill cooldown', skill['param3'], 15),
                                 ('burst duration', burst['param3'], 12),
                                 ('burst cooldown', burst['param4'], 18),
                                 ('burst energy', burst['param5'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('prune', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/prune.json', directory)
    _mentions(talents, 'combat2', ('扩散或星扩散反应', f'接下来{RECAST_WINDOW}秒内', RECAST_NAME, HAMMER_NAME))
    _mentions(talents, 'combat3', (BELL_NAME, HUNT_NAME, '视为元素爆发伤害'))
    _mentions(talents, 'passive1', ('扩散或星扩散反应', f'攻击力{A1_HAMMER_ATTACK}%', '视为元素爆发伤害'))
    _mentions(talents, 'passive2', (RALLY_NAME, f'超过{A4_ATTACK_FLOOR}的部分', '0.025%', f'至多提升{A4_MAX}%',
                                    f'持续{A4_DURATION}秒', '其他角色'))
    cons = read_json('ChineseSimplified/constellations/prune.json', directory)
    _mentions(cons, 'c1', (f'恢复{C1_ENERGY}点元素能量', f'每{C1_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c2', (WITCH_HUNT_NAME, f'攻击力提升{C2_BASE}%', f'攻击力提升{C2_STEP}%', f'提升至{C2_MAX}%',
                           '将移除原有的上述效果'))
    _mentions(cons, 'c4', ('再次弹起', f'{C4_RICOCHET_ATTACK}%攻击力'))
    _mentions(cons, 'c6', (f'延长{C6_DURATION}秒', f'攻击力提升{C6_ATTACK}点', f'持续{C6_BUFF_DURATION}秒',
                           '任意元素反应', '当前场上'))
