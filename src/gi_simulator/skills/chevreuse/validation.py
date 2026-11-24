"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, A1_SHRED, A1_DURATION,
                         A4_PER_1000_HP, A4_CAP, A4_DURATION, C1_ENERGY, C1_INTERVAL, C2_INTERVAL, C4_SHOTS,
                         C4_DURATION, C6_HEAL_RATIO, C6_BONUS, C6_DURATION, C6_STACKS)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'chevreuse {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['chevreuse']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param4']) != {ENERGY_MAX}:
        raise ValueError('chevreuse burst energy changed upstream')
    if set(values['combat2']['param4']) != {12} or set(values['combat2']['param8']) != {10}:
        raise ValueError('chevreuse heal duration or Surging Blade interval changed upstream')
    validate_character_names('chevreuse', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES,
                             terms=TERMS)
    talents = read_json('ChineseSimplified/talents/chevreuse.json', directory)
    _mentions(talents, 'combat2', ('触发超载反应时获得1枚「超量装药弹头」', '至多同时持有1枚'))
    _mentions(talents, 'passive1', ('均为火元素与雷元素', f'抗性降低{A1_SHRED}%', f'持续{A1_DURATION}秒'))
    _mentions(talents, 'passive2', ('每1000点生命值上限', f'攻击力提升{A4_PER_1000_HP}%', f'持续{A4_DURATION}秒',
                                    f'至多通过这种方式提升{A4_CAP}%'))
    cons = read_json('ChineseSimplified/constellations/chevreuse.json', directory)
    _mentions(cons, 'c1', (f'恢复{C1_ENERGY}点元素能量', f'每{C1_INTERVAL}秒'))
    _mentions(cons, 'c2', ('2次连锁殉爆', '120%攻击力', f'每{C2_INTERVAL}秒', '视为元素战技伤害'))
    _mentions(cons, 'c4', (f'持续{C4_DURATION}秒', f'{C4_SHOTS}次后移除'))
    _mentions(cons, 'c6', (f'生命值上限的{C6_HEAL_RATIO}%', f'{C6_BONUS}%火元素伤害加成', f'持续{C6_DURATION}秒',
                           f'至多叠加{C6_STACKS}层'))
