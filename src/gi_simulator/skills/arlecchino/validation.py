"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, PASSIVE_PYRO_BONUS,
                         SKILL_BOND_LIMIT, SKILL_LIMIT_DURATION, DIRECTIVE_DURATION, DIRECTIVE_TICKS, DUE_BOND,
                         A1_UPGRADE, MASQUE_CD_REDUCTION, MASQUE_CONSUME_INTERVAL, C1_BONUS, C2_INTERVAL,
                         C4_CD_REDUCTION, C4_ENERGY, C4_INTERVAL, C6_BURST_RATIO, C6_CRIT_RATE, C6_CRIT_DAMAGE,
                         C6_DURATION, C6_INTERVAL)

KEY = 'arlecchino'


def _constant(values, name, expected=None):
    if len(set(values)) != 1:
        raise ValueError(f'{KEY} {name} now varies by talent level; review mechanics')
    if expected is not None and values[0] != expected:
        raise ValueError(f'{KEY} {name} changed upstream: {values[0]!r} (expected {expected!r})')


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'{KEY} {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)[KEY]
    normal, skill, burst = values['combat1'], values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    _constant(normal['param13'], 'masque consumption', .075)
    _constant(normal['param14'], 'masque threshold', .3)
    _constant(skill['param4'], 'directive ticks', DIRECTIVE_TICKS)
    _constant(skill['param5'], 'skill cooldown')
    _constant(skill['param6'], 'directive interval')
    _constant(skill['param7'], 'directive bond', .65)
    _constant(burst['param3'], 'burst heal bond ratio')
    _constant(burst['param5'], 'burst cooldown')
    _constant(burst['param6'], 'burst energy', ENERGY_MAX)
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    labels = talents['combat1']['attributes']['labels']
    if '四段伤害|{param4:F1P}+{param4:F1P}' not in labels:
        raise ValueError(f'{KEY} normal attack 4 hit count changed')
    _mentions(talents, 'combat1', ('无法被附魔覆盖的火元素伤害', '普通攻击命中敌人时', '消耗当前7.5%的生命之契',
                                   f'每{MASQUE_CONSUME_INTERVAL}秒至多', f'冷却缩短{MASQUE_CD_REDUCTION}秒'))
    _mentions(talents, 'combat2', (f'血偿勒令持续{DIRECTIVE_DURATION}秒', f'至多造成{DIRECTIVE_TICKS}次伤害',
                                   '进行重击或施放元素爆发', f'施放元素战技后的{SKILL_LIMIT_DURATION}秒内',
                                   f'生命值上限{SKILL_BOND_LIMIT}%的生命之契'))
    _mentions(talents, 'combat3', ('回收并清除周围的血偿勒令', '清除元素战技「万相化灰」的冷却时间'))
    _mentions(talents, 'passive1', (f'在施加的{A1_UPGRADE}秒后', f'{DUE_BOND}%生命之契'))
    _mentions(talents, 'passive3', (f'{PASSIVE_PYRO_BONUS}%火元素伤害加成', '仅能通过厄月将升恢复生命值'))
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(cons, 'c1', (f'提高值为{C1_BONUS}%',))
    _mentions(cons, 'c2', ('施加时即为血偿勒令·结', '攻击力900%', f'每{C2_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c4', (f'缩短{C4_CD_REDUCTION}秒', f'恢复{C4_ENERGY}点元素能量', f'每{C4_INTERVAL}秒至多触发一次'))
    _mentions(cons, 'c6', (f'生命之契百分比的{C6_BURST_RATIO}%', f'施放万相化灰后的{C6_DURATION}秒内',
                           f'暴击率提升{C6_CRIT_RATE}%', f'暴击伤害提升{C6_CRIT_DAMAGE}%', f'每{C6_INTERVAL}秒至多触发一次'))
