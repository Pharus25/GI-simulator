"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SHRAPNEL_MAX, SHOT_COUNTS,
                         SHOT_SCALING, LUNAR_GAIN_INTERVAL, A1_DURATION, A1_BONUS, A4_ATTACK, A4_MAX_STACKS, C1_ENERGY,
                         C1_BURST_CDR, C2_CRIT_RATE, C4_SHRED, C4_DURATION, C6_CRIT_DAMAGE, SHRAPNEL_COUNTED)

EXPECTED_CONSTANTS = {
    ('combat2', 'param2'): .15,   # 超出 3 枚的每枚弹片增伤 15%
    ('combat2', 'param4'): 9,     # 战技冷却
    ('combat2', 'param6'): 7,     # 流涌之刃间隔
    ('combat3', 'param3'): 12,    # 支援炮击持续时间
    ('combat3', 'param4'): 15,    # 爆发冷却
    ('combat3', 'param5'): ENERGY_MAX,
    ('combat3', 'param6'): 2.4,   # 炮击积攒弹片的间隔
}


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'navia {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['navia']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    for (combat, param), expected in EXPECTED_CONSTANTS.items():
        if set(values[combat][param]) != {expected}:
            raise ValueError(f'navia {combat}.{param} changed upstream')
    validate_character_names('navia', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/navia.json', directory)
    shots = '/'.join(str(n) for n in SHOT_COUNTS)
    _mentions(talents, 'combat2', ('获取结晶反应产生的晶片', '触发月结晶反应', f'至多积攒{SHRAPNEL_MAX}枚',
                                   f'每{LUNAR_GAIN_INTERVAL}秒至多为娜维娅积攒1枚', '消耗所有的「裂晶弹片」',
                                   f'将分别打出{shots}枚「玫瑰晶弹」',
                                   f'全部命中时，将造成原本{SHOT_SCALING[SHOT_COUNTS[-1]] * 100:g}%的伤害',
                                   f'超过{SHRAPNEL_COUNTED}枚', '持续获取附近的结晶反应产生的晶片', '初始拥有2次可用次数'))
    _mentions(talents, 'combat3', ('积攒1枚「裂晶弹片」',))
    _mentions(talents, 'passive1', (f'{A1_DURATION}秒内', '无法被附魔覆盖的岩元素伤害', f'提升{A1_BONUS}%'))
    _mentions(talents, 'passive2', ('火元素/雷元素/冰元素/水元素', f'攻击力提升{A4_ATTACK}%', f'至多叠加{A4_MAX_STACKS}层'))
    cons = read_json('ChineseSimplified/constellations/navia.json', directory)
    _mentions(cons, 'c1', (f'恢复{C1_ENERGY}点元素能量', f'冷却时间减少{C1_BURST_CDR}秒', f'至多通过这种方式恢复{C1_ENERGY * 3}点'))
    _mentions(cons, 'c2', (f'暴击率提升{C2_CRIT_RATE}%', f'至多通过这种方式使其暴击率提高{C2_CRIT_RATE * 3}%',
                           '至多降下一次支援炮击', '视为元素爆发伤害'))
    _mentions(cons, 'c4', (f'岩元素抗性降低{C4_SHRED}%', f'持续{C4_DURATION}秒'))
    _mentions(cons, 'c6', (f'暴击伤害提升{C6_CRIT_DAMAGE}%', '将在施放后返还'))
