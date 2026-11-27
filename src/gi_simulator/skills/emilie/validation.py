"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SCENT_INTERVAL, RESET_SECONDS,
                         BURST_TICK_SECONDS, BURST_MARK_SECONDS, A1_MULTIPLIER, A4_PER_1000_ATTACK, A4_CAP, C1_BONUS,
                         C1_INTERVAL, C2_SHRED, C2_DURATION, C4_EXTENSION, C4_MARK_REDUCTION, C6_DURATION, C6_SCENTS,
                         C6_INTERVAL, C6_RATIO)

EXPECTED_CONSTANTS = {
    ('combat2', 'param4'): 22,    # 柔灯之匣持续时间
    ('combat2', 'param6'): 10,    # 灵息之刺冷却间隔
    ('combat2', 'param7'): 14,    # 战技冷却
    ('combat3', 'param2'): 2.8,   # 三阶持续时间
    ('combat3', 'param3'): 13.5,  # 爆发冷却
    ('combat3', 'param4'): ENERGY_MAX,
}


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'emilie {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['emilie']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    for (combat, param), expected in EXPECTED_CONSTANTS.items():
        if set(values[combat][param]) != {expected}:
            raise ValueError(f'emilie {combat}.{param} changed upstream')
    validate_character_names('emilie', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/emilie.json', directory)
    labels = talents['combat2']['attributes']['labels']
    if not any(label.startswith('柔灯之匣·二阶攻击伤害') and label.endswith('*2') for label in labels):
        raise ValueError('emilie level 2 Lumidouce Case no longer fires two shots')
    _mentions(talents, 'combat2', ('燃烧状态', f'每{SCENT_INTERVAL}秒至多通过这种方式产生一枚香韵', '萃集两枚香韵后',
                                   '额外发射一枚纯露芳息', '同时至多存在一个', '初始品阶为一阶', '至多提升至二阶',
                                   f'若{RESET_SECONDS}秒内未萃集香韵', '回到一阶'))
    _mentions(talents, 'combat3', ('柔灯之匣·三阶', '收存已有的柔灯之匣', '不会萃集附近的香韵',
                                   f'每{BURST_TICK_SECONDS:g}秒将会降下一枚香露',
                                   f'每名敌人每{BURST_MARK_SECONDS:g}秒只能被选为一次目标', '重新创造柔灯之匣·一阶',
                                   '重置其持续时间', '不会生成柔灯之匣'))
    _mentions(talents, 'passive1', ('每萃集两枚香韵', '柔灯之匣·二阶', f'攻击力{A1_MULTIPLIER}%',
                                    '该伤害不被视为元素战技伤害'))
    _mentions(talents, 'passive2', ('燃烧状态', f'每1000点攻击力都将提升{A4_PER_1000_ATTACK}%伤害',
                                    f'至多通过这种方式提升{A4_CAP}%伤害'))
    cons = read_json('ChineseSimplified/constellations/emilie.json', directory)
    _mentions(cons, 'c1', (f'伤害提升{C1_BONUS}%', '触发燃烧反应', '处于燃烧状态下的敌人造成草元素伤害',
                           '额外生成一枚香韵', f'每{C1_INTERVAL:g}秒至多触发一次'))
    _mentions(cons, 'c2', (f'草元素抗性降低{C2_SHRED}%', f'持续{C2_DURATION}秒'))
    _mentions(cons, 'c4', (f'延长{C4_EXTENSION}秒', f'间隔降低{C4_MARK_REDUCTION:g}秒'))
    _mentions(cons, 'c6', (f'持续{C6_DURATION}秒', '普通攻击或重击后', '无法被附魔覆盖的草元素伤害',
                           f'攻击力的{C6_RATIO}%', f'产生{C6_SCENTS}枚香韵', f'每{C6_INTERVAL}秒至多获得一次'))
