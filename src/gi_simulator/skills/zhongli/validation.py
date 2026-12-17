"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import read_json, validate_character_names, validate_skill_arrays
from .definition import (DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS, ENERGY_MAX, SHIELD_SHRED, A4_ATTACKS,
                         A4_SKILL, A4_BURST, A1_FORTIFY, A1_MAX_STACKS, FORTIFY_NAME, C6_HEAL_RATIO, C6_HEAL_CAP)


def _mentions(record, part, phrases):
    missing = [p for p in phrases if p not in record[part]['description']]
    if missing:
        raise ValueError(f'zhongli {part} description no longer mentions {missing}')


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    values = read_json('stats/talents.json', directory)['zhongli']
    validate_skill_arrays({**{f'combat2.{k}': v for k, v in values['combat2'].items()},
                           **{f'combat3.{k}': v for k, v in values['combat3'].items()}})
    if set(values['combat3']['param4']) != {ENERGY_MAX}:
        raise ValueError('zhongli burst energy changed upstream')
    validate_character_names('zhongli', directory, talents=TALENT_NAMES, constellations=CONSTELLATION_NAMES, terms=TERMS)
    talents = read_json('ChineseSimplified/talents/zhongli.json', directory)
    _mentions(talents, 'combat2', (f'所有元素抗性与物理抗性降低{SHIELD_SHRED}%', '与周围的其他岩元素创造物间歇进行原岩共鸣'))
    _mentions(talents, 'passive1', (FORTIFY_NAME, f'护盾强效提升{A1_FORTIFY}%', f'至多叠加{A1_MAX_STACKS}次',
                                    '持续直到玉璋护盾消失'))
    _mentions(talents, 'passive2', (f'生命值上限的{A4_ATTACKS}%', f'生命值上限的{A4_SKILL}%', f'生命值上限的{A4_BURST}%'))
    cons = read_json('ChineseSimplified/constellations/zhongli.json', directory)
    _mentions(cons, 'c1', ('至多可以同时存在2个',))
    _mentions(cons, 'c2', ('玉璋护盾',))
    _mentions(cons, 'c6', ('玉璋护盾受到伤害时', '当前角色', f'伤害的{C6_HEAL_RATIO}%', f'最大生命值的{C6_HEAL_CAP}%'))
