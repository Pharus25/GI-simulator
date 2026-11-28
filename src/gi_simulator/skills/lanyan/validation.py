"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, RING_ABSORBED_RATIO,
                         A4_RING_MASTERY, A4_BURST_MASTERY, C2_RESTORE, C2_INTERVAL, C4_MASTERY, C4_DURATION)

KEY = 'lanyan'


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


def _labels(record, part, phrases):
    labels = '\n'.join(record[part]['attributes']['labels'])
    missing = [p for p in phrases if p not in labels]
    if missing:
        raise ValueError(f'{KEY} {part} labels no longer contain {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    # 护盾 12.5 秒、战技冷却 16 秒（帧数据 960 帧）；爆发冷却 15 秒（900 帧）、能量 60。
    _constant(skill['param4'], 'shield duration', 12.5)
    _constant(skill['param5'], 'skill cooldown', 16)
    _constant(burst['param2'], 'burst cooldown', 15)
    _constant(burst['param3'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    _labels(talents, 'combat1', ('重击伤害|{param7:F1P}*3',))
    _labels(talents, 'combat2', ('翦月环伤害|{param1:F1P}', '护盾吸收量|{param2:F1P}攻击力+{param3:I}'))
    _labels(talents, 'combat3', ('技能伤害|{param1:F1P}*3',))
    _mentions(talents, 'combat2', ('攻击力', '风元素伤害有250%的吸收效果', '回旋两次', '点按元素战技或点按普通攻击'))
    _mentions(talents, 'passive1', ('水元素/火元素/冰元素/雷元素', '250%的吸收效果',
                                    f'原本{RING_ABSORBED_RATIO * 100:g}%对应元素伤害', '视为元素战技伤害'))
    _mentions(talents, 'passive2', (f'元素精通的{A4_RING_MASTERY}%和{A4_BURST_MASTERY}%',))
    constellations = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(constellations, 'c1', ('额外抛出一枚翦月环', '需要解锁突破天赋'))
    _mentions(constellations, 'c2', ('当前场上角色的普通攻击', f'恢复{C2_RESTORE}%凤缕护盾的伤害吸收量',
                                     '至多恢复至创造护盾时的伤害吸收量', f'每{C2_INTERVAL}秒至多触发一次'))
    _mentions(constellations, 'c4', (f'{C4_DURATION}秒内', f'元素精通提升{C4_MASTERY}点'))
    _mentions(constellations, 'c6', ('可使用次数增加1次',))
