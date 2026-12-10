"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, ENHANCE_THRESHOLD,
                         DRAIN_INTERVAL, A1_THRESHOLD, A1_BONUS, A1_HEAL, A1_INTERVAL, A4_MAX, A4_ATTACK, C1_BONUS,
                         C1_INTERVAL, C1_EXTENSION, C2_BONUS, C4_HEAL, C4_ACTIVE_SPEED, C4_ACTIVE_DURATION,
                         C4_PARTY_SPEED, C4_PARTY_DURATION, C6_CRIT_RATE, C6_CRIT_DAMAGE)

KEY = 'wriothesley'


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
    skill, burst = values['combat2'], values['combat3']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in skill.items()},
                           **{f'combat3.{k}': v for k, v in burst.items()}})
    _constant(skill['param2'], 'chilling hp cost', .045)
    _constant(skill['param3'], 'chilling duration', 10)
    _constant(skill['param4'], 'skill cooldown', 16)
    _constant(burst['param3'], 'burst cooldown', 15)
    _constant(burst['param4'], 'burst energy', ENERGY_MAX)
    _constant(burst['param5'], 'surging blade cooldown', 10)
    validate_character_names(KEY, directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json(f'ChineseSimplified/talents/{KEY}.json', directory)
    if '四段伤害|{param4:F1P}+{param5:F1P}' not in talents['combat1']['attributes']['labels']:
        raise ValueError(f'{KEY} normal attack 4 hit count changed')
    if '技能伤害|{param1:F2P}*5' not in talents['combat3']['attributes']['labels']:
        raise ValueError(f'{KEY} burst hit count changed')
    _mentions(talents, 'combat1', ('普通攻击连击段数不会重置',))
    _mentions(talents, 'combat2', (f'生命值高于{ENHANCE_THRESHOLD}%时', f'每{DRAIN_INTERVAL}秒至多因此损失一次生命值',
                                   '效果将在莱欧斯利退场时解除'))
    _mentions(talents, 'passive1', (f'生命值低于{A1_THRESHOLD}%时', f'造成的伤害提升{A1_BONUS}%',
                                    f'莱欧斯利生命值上限的{A1_HEAL}%', f'每{A1_INTERVAL}秒至多'))
    _mentions(talents, 'passive2', ('当前生命值提升或降低时', f'至多叠加至{A4_MAX}层', f'攻击力提升{A4_ATTACK}%'))
    cons = read_json(f'ChineseSimplified/constellations/{KEY}.json', directory)
    _mentions(cons, 'c1', ('斥逐拳的第五段攻击命中时', f'每{C1_INTERVAL}秒至多获得一次', f'进一步提升至{C1_BONUS}%',
                           f'该状态的持续时间延长{C1_EXTENSION}秒', '至多通过这种方式延长一次'))
    _mentions(cons, 'c2', (f'造成的伤害提升{C2_BONUS}%',))
    _mentions(cons, 'c4', (f'提升为{C4_HEAL}%生命值上限', f'攻击速度提升{C4_ACTIVE_SPEED}%，持续{C4_ACTIVE_DURATION}秒',
                           f'攻击速度提升{C4_PARTY_SPEED}%，持续{C4_PARTY_DURATION}秒', '无法叠加'))
    _mentions(cons, 'c6', (f'暴击率提升{C6_CRIT_RATE}%', f'暴击伤害提升{C6_CRIT_DAMAGE}%', '造成原本100%的冰元素伤害',
                           '视为重击伤害'))
