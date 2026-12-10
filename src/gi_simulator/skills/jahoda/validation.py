"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_PYRO_DAMAGE,
                         A1_HYDRO_HEALING, A1_CRYO_INTERVAL, A4_THRESHOLD, A4_MASTERY, A4_DURATION, C1_CHANCE,
                         C4_ENERGY, C6_CRIT_RATE, C6_CRIT_DAMAGE, C6_DURATION, FLASK_NAME, MEOWBALL_NAME, ROBOT_NAME)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'jahoda {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'jahoda {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'jahoda {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    if DEFINITION.components['robot_a1'].ratio * 100 != A1_PYRO_DAMAGE:
        raise ValueError('jahoda robot_a1 ratio must match A1_PYRO_DAMAGE')
    values = read_json('stats/talents.json', directory)['jahoda']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('skill cooldown', skill['param6'], 15),
                                 ('meowball energy', skill['param9'], 2),
                                 ('meowball energy interval', skill['param10'], 3.5),
                                 ('burst duration', burst['param3'], 12),
                                 ('burst cooldown', burst['param8'], 18),
                                 ('burst energy', burst['param9'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('jahoda', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/jahoda.json', directory)
    _mentions(talents, 'combat2', ('火元素、水元素、雷元素或冰元素附着', '持续时间结束或再次施放时', '装满时',
                                   '月兆·满辉', MEOWBALL_NAME, '恢复2点元素能量', '每3.5秒至多触发一次'))
    _mentions(talents, 'combat3', (f'两枚**{ROBOT_NAME}**', '风元素伤害'))
    _mentions(talents, 'passive1', (f'原本{A1_PYRO_DAMAGE}%的伤害', f'原本{A1_HYDRO_HEALING}%的治疗量',
                                    '数量增加一个', f'攻击间隔减少{A1_CRYO_INTERVAL}%',
                                    '按照火元素、水元素、雷元素、冰元素的顺序'))
    _mentions(talents, 'passive2', ('当前场上角色', f'生命值高于{A4_THRESHOLD}%', f'元素精通提升{A4_MASTERY}点',
                                    f'持续{A4_DURATION}秒'))
    _mentions(talents, 'passive3', ('月兆将会上升一级',))
    cons = read_json('ChineseSimplified/constellations/jahoda.json', directory)
    _mentions(cons, 'c1', (MEOWBALL_NAME, f'{C1_CHANCE}%的概率进行一次弹跳'))
    _mentions(cons, 'c2', ('月兆·满辉', '至多两种元素类型'))
    _mentions(cons, 'c4', ('发生元素转化', f'回复{C4_ENERGY}点元素能量'))
    _mentions(cons, 'c6', ('月兆·满辉', f'{FLASK_NAME}**装满后的{C6_DURATION}秒内', '月兆角色',
                           f'暴击率提升{C6_CRIT_RATE}%', f'暴击伤害提升{C6_CRIT_DAMAGE}%'))
