"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, NIGHTSOUL_MAX,
                         BLESSING_DURATION, BLESSING_POINTS_PER_SECOND, LOOP_SHOT_POINTS, BLIND_SPOT_POINTS,
                         BURST_EXTENSION, A1_POINTS, A1_INTERVAL, A4_DURATION, A4_MAX_STACKS, A4_RATIO, C1_CRIT_DAMAGE,
                         C2_SHRED, C2_DURATION, C2_BONUS, C4_ENERGY, C4_INTERVAL, C4_BURST_BONUS, C6_MULTIPLIER)

EXPECTED_CONSTANTS = {
    ('combat2', 'param3'): 18,            # 战技冷却
    ('combat2', 'param4'): NIGHTSOUL_MAX,
    ('combat3', 'param3'): 15,            # 圣龙阿乔持续时间
    ('combat3', 'param4'): 18,            # 爆发冷却
    ('combat3', 'param5'): ENERGY_MAX,
}


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'kinich {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['kinich']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    for (combat, param), expected in EXPECTED_CONSTANTS.items():
        if set(values[combat][param]) != {expected}:
            raise ValueError(f'kinich {combat}.{param} changed upstream')
    validate_character_names('kinich', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/kinich.json', directory)
    _mentions(talents, 'combat2', ('以0点夜魂值进入夜魂加持状态', f'持续{BLESSING_DURATION}秒',
                                   f'每秒将产生{BLESSING_POINTS_PER_SECOND}点夜魂值', '视为元素战技伤害',
                                   f'并产生{LOOP_SHOT_POINTS}点夜魂值', '夜魂值达到上限时', '消耗所有夜魂值',
                                   f'产生{BLIND_SPOT_POINTS}点夜魂值'))
    _mentions(talents, 'combat3', (f'延长{BURST_EXTENSION:g}秒',))
    _mentions(talents, 'passive1', ('燃烧反应或烈绽放反应', f'产生{A1_POINTS}点夜魂值', f'每{A1_INTERVAL:g}秒至多',
                                    '持续直至基尼奇此次夜魂加持状态结束'))
    _mentions(talents, 'passive2', ('夜魂迸发', f'持续{A4_DURATION}秒', f'至多叠加{A4_MAX_STACKS}层', '消耗所有',
                                    f'攻击力的{A4_RATIO}%提高'))
    cons = read_json('ChineseSimplified/constellations/kinich.json', directory)
    _mentions(cons, 'c1', (f'暴击伤害提升{C1_CRIT_DAMAGE}%',))
    _mentions(cons, 'c2', (f'草元素抗性降低{C2_SHRED}%', f'持续{C2_DURATION}秒', '首次迴猎贯鳞炮',
                           f'造成的伤害提升{C2_BONUS}%'))
    _mentions(cons, 'c4', (f'恢复{C4_ENERGY}点元素能量', f'每{C4_INTERVAL:g}秒至多', f'伤害提升{C4_BURST_BONUS}%'))
    _mentions(cons, 'c6', ('弹跳一次', f'攻击力{C6_MULTIPLIER}%'))
