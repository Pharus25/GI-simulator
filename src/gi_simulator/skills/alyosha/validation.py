"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_HEAL_ATTACK, A4_MAX,
                         STELLAR_BONUS, C1_ENERGY, C1_INTERVAL, C2_DURATION, C4_HEAL_ATTACK, C6_STACKS, C6_MASTERY,
                         MARK_NAME, PRECISION_NAME, TUGARIN_NAME, FIELD_NAME)


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'alyosha {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'alyosha {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'alyosha {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    """核对用到的全部上游参数、名称和实现假设。"""
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['alyosha']
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    for name, data, expected in (('skill cooldown', skill['param3'], 15),
                                 ('mark duration', skill['param4'], 15),
                                 ('precision duration', skill['param6'], 15),
                                 ('burst duration', burst['param3'], 14),
                                 ('burst cooldown', burst['param4'], 18),
                                 ('burst energy', burst['param5'], ENERGY_MAX)):
        _constant(data, name, expected)
    validate_character_names('alyosha', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/alyosha.json', directory)
    _mentions(talents, 'combat1', (f'最后一击命中的敌人施加**{MARK_NAME}**',))
    _mentions(talents, 'combat2', (f'对命中的敌人施加**{MARK_NAME}**', '雷元素范围伤害'))
    _mentions(talents, 'combat3', ('每隔2秒', f'还会激活{MARK_NAME}', TUGARIN_NAME, FIELD_NAME))
    _mentions(talents, 'passive1', ('当前场上角色', f'攻击力的{A1_HEAL_ATTACK}%'))
    _mentions(talents, 'passive2', ('每1%元素充能效率', '提升0.35%', f'至多提升至{A4_MAX}%'))
    _mentions(talents, 'passive3', (PRECISION_NAME, '处于场上时', f'星超导反应伤害提升{STELLAR_BONUS}%'))
    cons = read_json('ChineseSimplified/constellations/alyosha.json', directory)
    _mentions(cons, 'c1', ('雷元素相关反应', f'恢复{C1_ENERGY}点元素能量', f'每{C1_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c2', (f'持续时间延长{C2_DURATION}秒', f'施加**{MARK_NAME}**', '不会激活已有的'))
    _mentions(cons, 'c4', ('生命值百分比最低的角色', f'攻击力的{C4_HEAL_ATTACK}%'))
    _mentions(cons, 'c6', (f'至多叠加{C6_STACKS}层', f'元素精通提升{C6_MASTERY}点', '当前场上角色'))
